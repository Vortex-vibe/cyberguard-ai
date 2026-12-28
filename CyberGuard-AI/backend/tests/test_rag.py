from app.rag.assistant import answer_question, search_knowledge
from tests.conftest import API, auth


def test_rag_search_finds_relevant_chunks():
    results = search_knowledge("how does isolation forest detect anomalies")
    assert results
    assert any("isolation" in (r["title"] + r["text"]).lower() for r in results)


def test_assistant_fallback_has_sources_and_disclaimer(client, viewer):
    resp = client.post(f"{API}/assistant/chat",
                       json={"message": "How should we respond to botnet beaconing?"},
                       headers=auth(viewer))
    assert resp.status_code == 200, resp.text
    body = resp.json()
    # No GEMINI_API_KEY in tests -> extractive fallback, never fabricated.
    assert body["engine"] == "extractive-fallback"
    assert body["sources"], "fallback answers must cite sources"
    assert body["disclaimer"]
    assert len(body["answer"]) > 100


def test_gemini_fallback_without_key():
    result = answer_question("What is network segmentation?")
    assert result["engine"] == "extractive-fallback"
    assert result["sources"]


def test_knowledge_articles(client, viewer):
    listing = client.get(f"{API}/knowledge/articles", headers=auth(viewer))
    assert listing.status_code == 200
    items = listing.json()["items"]
    assert len(items) == 13
    slugs = {a["slug"] for a in items}
    assert {"malware-concepts", "phishing", "ddos-concepts",
            "network-security-best-practices", "botnet-traffic"} <= slugs
    assert all(a["references"] for a in items)

    search = client.get(f"{API}/knowledge/articles", params={"search": "isolation"},
                        headers=auth(viewer))
    assert search.json()["items"]

    slug = items[0]["slug"]
    article = client.get(f"{API}/knowledge/articles/{slug}", headers=auth(viewer))
    assert article.status_code == 200 and article.json()["body"]
    assert client.get(f"{API}/knowledge/articles/nope",
                      headers=auth(viewer)).status_code == 404


class _FakeGeminiResponse:
    def __init__(self, status_code=200, text="Photosynthesis converts light into chemical energy."):
        self.status_code = status_code
        self._text = text

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": self._text}]}}]}


def test_gemini_answers_general_question_with_grounding(monkeypatch):
    from app.rag import assistant

    captured = {}

    def fake_post(url, json=None, headers=None, timeout=None):
        captured["url"] = url
        captured["payload"] = json
        captured["headers"] = headers
        return _FakeGeminiResponse()

    monkeypatch.setattr(assistant.settings, "gemini_api_key", "test-key-not-real")
    monkeypatch.setattr(assistant.settings, "gemini_model", "gemini-3.8-flash")
    monkeypatch.setattr(assistant.httpx, "post", fake_post)

    result = answer_question(
        "Explain photosynthesis",
        history=[{"role": "user", "content": "Hi"},
                 {"role": "assistant", "content": "Hello!"}])

    assert result["engine"] == "gemini"
    assert "Photosynthesis" in result["answer"]
    assert captured["url"].endswith("/gemini-3.8-flash:generateContent")
    assert captured["headers"]["x-goog-api-key"] == "test-key-not-real"
    payload = captured["payload"]
    system = payload["systemInstruction"]["parts"][0]["text"]
    assert "ANY question" in system
    assert "Never invent stored-data" in system
    # History turns come first (assistant -> model), then grounded question.
    assert payload["contents"][0]["role"] == "user"
    assert payload["contents"][1]["role"] == "model"
    final = payload["contents"][-1]["parts"][0]["text"]
    assert "Website context:" in final and "CyberGuard AI" in final
    assert "Live Traffic" in final
    assert "User question: Explain photosynthesis" in final


def test_gemini_model_fallback_on_404(monkeypatch):
    from app.rag import assistant

    urls = []

    def fake_post(url, json=None, headers=None, timeout=None):
        urls.append(url)
        if len(urls) == 1:
            return _FakeGeminiResponse(status_code=404)
        return _FakeGeminiResponse(text="Fallback model answer.")

    monkeypatch.setattr(assistant.settings, "gemini_api_key", "test-key-not-real")
    monkeypatch.setattr(assistant.settings, "gemini_model", "gemini-retired-model")
    monkeypatch.setattr(assistant.httpx, "post", fake_post)

    result = answer_question("What is 2+2?")
    assert result["engine"] == "gemini"
    assert result["answer"] == "Fallback model answer."
    assert "gemini-retired-model" in urls[0]
    assert "gemini-3.8-flash" in urls[1]


def test_no_key_fallback_explains_gemini_not_configured(monkeypatch):
    from app.rag import assistant

    monkeypatch.setattr(assistant.settings, "gemini_api_key", None)
    result = answer_question("Explain photosynthesis")
    assert result["engine"] == "extractive-fallback"
    assert "Gemini is not configured yet" in result["answer"]
    assert "GEMINI_API_KEY" in result["answer"]
    assert "any question" in result["answer"]

    kb_result = answer_question("What is network segmentation?")
    assert kb_result["engine"] == "extractive-fallback"
    assert "Gemini is not configured yet" in kb_result["answer"]
    assert kb_result["sources"]

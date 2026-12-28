"""Academic project report generator.

Builds CyberGuard_AI_Project_Report.pdf/.docx into generated_reports/:
cover, certificate, declaration, acknowledgement, table of contents,
7 chapters, references. A4, Times 12pt, 1.5 spacing, margins 1.5in left /
1in elsewhere, page numbers, chapter-wise figure numbering + captions.
Screenshots from screenshots/ are embedded when present; otherwise
labelled placeholder diagrams are generated with matplotlib.

CLI:  python -m app.reports.academic
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from app.core.config import settings  # noqa: E402

TITLE = "CyberGuard AI: Machine-Learning-Based Botnet Traffic Detection with Anomaly Analysis, Rule Engine and Retrieval-Augmented Assistance"
AUTHOR = "Ayush Kumar (SCA24CA0009)"
GUIDE = "Akancha Minz"
INSTITUTION = "School of Computer Applications, Dayananda Sagar University"

CHAPTERS: list[dict] = [
    {"title": "Introduction", "sections": [
        ("Background", "Botnets remain one of the most persistent threats to organisational networks. Compromised hosts controlled remotely by an attacker are used for spam, credential theft, distributed denial of service and as footholds for ransomware. Because command-and-control traffic is automated, it differs statistically from human-generated traffic, which makes flow-level machine learning an attractive detection approach: it needs only aggregated flow statistics, not packet payloads, and therefore scales and respects privacy better than deep packet inspection."),
        ("Problem statement", "Traditional signature-based intrusion detection cannot recognise novel botnet variants, while purely unsupervised anomaly detectors generate alerts that analysts struggle to interpret. Security teams need a system that combines multiple independent detection signals, explains its outputs transparently, supports investigation workflows, and produces auditable reports. CyberGuard AI addresses this gap as an educational, full-stack prototype."),
        ("Objectives", "The objectives are: (1) classify network flows as BENIGN or BOT with a Random Forest trained on CIC-IDS2017-style features; (2) detect anomalous flows with an Isolation Forest; (3) apply a deterministic rule engine for known suspicious patterns; (4) combine signals into a transparent, factor-listed risk score that is never presented as a probability; (5) provide role-based access, investigations, events and notifications; (6) answer analyst questions with a retrieval-augmented assistant that cites sources and falls back gracefully without external APIs; and (7) generate PDF/DOCX reports including this academic report."),
        ("Scope and limitations", "Training data shipped with the project is a deterministically simulated, clearly labelled CIC-IDS2017-style sample; users may upload real CIC-IDS2017 CSV files for analysis. The system analyses flow records, it does not capture live packets, and its event stream is an application-event simulation. Metrics reported here describe held-out simulated data only."),
    ]},
    {"title": "Literature Review", "sections": [
        ("Intrusion detection approaches", "Intrusion detection systems are conventionally divided into signature-based and anomaly-based families (NIST SP 800-94). Signature systems are precise for known attacks but blind to zero-days; anomaly systems can surface novel behaviour at the cost of false positives. Hybrid designs that correlate several detectors are widely recommended in the literature and motivate the multi-engine design adopted here."),
        ("Machine learning for flow classification", "Ensemble tree methods such as Random Forest are consistently strong baselines for tabular flow features: they handle mixed scales, capture feature interactions, and provide feature-importance estimates. Studies on CIC-IDS2017 report high accuracy, though later work warns that benchmark artefacts and labelling issues can inflate results, reinforcing the need for honest held-out evaluation and caveats."),
        ("Unsupervised anomaly detection", "Isolation Forest (Liu, Ting and Zhou, 2008) isolates outliers through random recursive partitioning and is a standard unsupervised baseline for network telemetry. Its contamination parameter directly trades alert volume against sensitivity, an operational concern this project exposes to administrators."),
        ("Retrieval-augmented generation", "Retrieval-augmented generation grounds language-model answers in a curated corpus, reducing fabrication and enabling citations. This project implements TF-IDF retrieval over a cybersecurity knowledge base by default, with optional ChromaDB/Sentence-Transformers embeddings and optional Gemini generation, plus an extractive fallback that composes answers only from retrieved text."),
    ], "table": ("Comparison of detection approaches",
                 [["Approach", "Strength", "Weakness"],
                  ["Signature/rules", "Precise, explainable", "Misses novel attacks"],
                  ["Random Forest", "Accurate on known patterns", "Needs labelled data"],
                  ["Isolation Forest", "Finds novel deviations", "False positives"],
                  ["Hybrid (this work)", "Independent corroborating signals", "More moving parts"]])},
    {"title": "System Analysis and Requirements", "sections": [
        ("Requirements", "Functional requirements include authenticated role-based access (Administrator, Analyst, Viewer), CSV upload with header mapping and validation, per-row multi-engine analysis with persistence, filtering/search/sorting/pagination, CSV export, security events, investigations with notes, notifications, an AI assistant with cited sources, model management, report generation and a WebSocket event stream. Non-functional requirements emphasise honest labelling of simulated data, safe error handling, rate limiting, audit logging and operation without external services."),
        ("Users and roles", "Three roles govern access: Administrators manage users, model training and anomaly configuration; Analysts perform analysis, investigations, event handling and reporting; Viewers have read-only access plus profile management and the AI assistant. Registration, login, refresh-token rotation, logout and profile/password management are required, with every significant action audit-logged."),
        ("Hardware and software requirements", "Development requires Python 3.12, Node.js 24 and a modern browser; the reference deployment uses Docker Compose with PostgreSQL 16 and Redis 7, while local development runs on SQLite with no external services. A modest laptop (4 GB RAM) suffices because the training set and models are intentionally small."),
    ], "table": ("Functional requirements summary",
                 [["Module", "Key requirement"],
                  ["Authentication", "Register/login/refresh, RBAC, audit log"],
                  ["Traffic analysis", "CSV upload, mapping, multi-engine results, export"],
                  ["Investigations", "CRUD, notes, attach sessions, report export"],
                  ["AI assistant", "RAG with cited sources, graceful fallback"],
                  ["Reporting", "PDF/DOCX analysis + academic reports"]])},
    {"title": "System Design and Architecture", "sections": [
        ("Architecture", "The backend is a FastAPI application organised into api, core, database, models, schemas, services, ml, rag, reports and websocket packages, using SQLAlchemy with SQLite for development and PostgreSQL in Docker, Alembic migrations, JWT authentication with PBKDF2 password hashing, and optional Redis pub/sub. The frontend is a Next.js/TypeScript application consuming the versioned REST API under /api/v1 and the /ws/events WebSocket."),
        ("Data design", "Thirteen tables model roles, users, analysis sessions, traffic records, predictions, anomaly results, security events, investigations, investigation notes, notifications, reports, model versions and audit logs, with foreign keys, indexes and timestamps. Each traffic record stores its 21 flow features and data-quality issues; predictions store label, confidence, rule hits and the factor-listed risk score, keeping every engine's output separately auditable."),
        ("Risk scoring design", "Risk is a transparent points model: BOT label contributes 40 points plus a confidence-band contribution of 5-20, an anomaly flag 20, rule hits 2-15 each capped at 30, and data-quality issues 2 each capped at 10, giving levels low (<25), medium (<50), high (<75) and critical (>=75). Every contributing factor is listed with its points, and the score is explicitly never called a probability."),
    ]},
    {"title": "Implementation and Screenshots", "sections": [
        ("Backend implementation", "FastAPI routers implement the documented API contract exactly: authentication with 30-minute access and 7-day refresh JWTs (the first registered user becomes Administrator for demo usability, subsequent users are Viewers), dashboard and health endpoints, traffic analysis, events, investigations, assistant/knowledge, anomaly configuration, model management, reports, notifications and admin endpoints. Viewer accounts are read-only except profile and assistant chat; Analysts can write; Administrators manage users, training and configuration."),
        ("Machine-learning implementation", "A seeded generator produces overlapping BENIGN/BOT distributions over the 21 CIC-IDS2017-style features. A 120-tree Random Forest and a 100-tree Isolation Forest are trained on an 80/20 stratified split; real holdout metrics, confusion matrix and feature importance are persisted to model_info.json and joblib artifacts, with lazy train-on-first-use when artifacts are missing. The rule engine checks patterns such as SYN-flood-like flag ratios, RST storms, tiny packets at high rate, huge flow byte rates, one-way traffic, extreme inter-arrival regularity and invalid values."),
        ("Assistant implementation", "Thirteen knowledge articles covering botnets, malware, phishing, DDoS, network-security best practices, anomaly detection, Random Forest, Isolation Forest, CIC-IDS2017, incident response, segmentation, vulnerability management and logging/SIEM are chunked and indexed with TF-IDF. The assistant optionally calls Gemini when an API key is configured, with timeout and fallback; otherwise it composes an extractive answer from retrieved chunks and, when a session or investigation is referenced, a summary computed from stored database rows. Sources and a disclaimer accompany every answer."),
        ("Reporting implementation", "ReportLab and python-docx generate analysis and investigation reports with matplotlib classification and risk charts. This academic report is generated by the same subsystem with A4 pages, Times 12pt, 1.5 spacing, prescribed margins, page numbers and chapter-wise figure captions, embedding screenshots when available."),
    ]},
    {"title": "Testing and Results", "sections": [
        ("Test strategy", "The backend ships a pytest suite using FastAPI's TestClient against a temporary SQLite database and temporary model directory, so tests are self-contained and do not touch development data. Coverage includes authentication (register/login/refresh/me), RBAC (Viewer write blocked, non-admin blocked from admin endpoints), CSV upload with records and export, single prediction, anomaly summary and configuration authorisation, rule-engine units, RAG search and assistant fallback sources, Gemini fallback without a key, event filtering, investigation CRUD with notes, PDF/DOCX report generation and download, model metrics presence, health, the WebSocket hello event, and upload validation rejecting bad files."),
        ("Results", "At delivery the backend pytest suite passed 19 tests, the frontend Vitest suite passed 13 tests across 4 files, the TypeScript check (tsc --noEmit) passed, and the Next.js production build succeeded for all 16 routes. Full commands and outcomes are recorded in documentation/BUILD_STATUS.md."),
        ("Manual verification", "Beyond automated tests, the seeded demo accounts (Administrator, Analyst, Viewer) allow manual verification of each role's capabilities, the sample analysis session demonstrates end-to-end flow, and generated reports are inspected for layout, charts and honest data labelling."),
        ("Model performance", "Holdout metrics from the trained model (accuracy, precision, recall, F1 and the confusion matrix) are inserted from model_info.json when available and summarised in the table below. Because training and holdout data are simulated with overlapping distributions and label noise, these figures demonstrate the pipeline's correctness rather than real-world detection capability."),
        ("Discussion", "The multi-engine design proved valuable in interpretation: flows where the classifier and anomaly detector disagree are exactly the cases analysts should review, and the factor-listed risk score makes prioritisation auditable. The extractive assistant fallback guarantees useful, cited answers with no external dependency, while optional Gemini and embedding retrieval upgrade answer fluency and recall when configured."),
        ("Limitations", "Simulated training data, a 21-feature subset, binary BENIGN/BOT labels, in-process rate limiting and event bus by default, and no live packet capture are the principal limitations. Each is labelled in the product UI and documentation rather than hidden."),
    ], "table": ("Representative test areas",
                 [["Area", "Example check"],
                  ["Authentication", "Register, login, refresh, /auth/me"],
                  ["RBAC", "Viewer POST /investigations returns 403"],
                  ["Analysis", "Upload CSV, list records, export CSV"],
                  ["Assistant", "Fallback answer includes sources"],
                  ["Reports", "PDF and DOCX downloads are non-empty"]])},
    {"title": "Conclusion and Future Scope", "sections": [
        ("Conclusion", "CyberGuard AI delivers a complete, honest prototype of ML-assisted botnet detection: authenticated role-based access, multi-engine flow analysis with transparent risk scoring, investigations and events, a cited retrieval-augmented assistant with graceful fallbacks, real-time application events, and PDF/DOCX reporting including this report. Its central design principle is that every number shown can be traced to a stored record, a listed risk factor, or a cited source."),
        ("Future scope", "Future work includes training and validating on the real CIC-IDS2017 and newer CIC datasets, multi-class attack classification, streaming ingestion from flow collectors, drift monitoring and scheduled retraining, richer embeddings by default, multi-tenancy, and integration with SIEM platforms via syslog/CEF export."),
    ]},
]

REFERENCES = [
    "Canadian Institute for Cybersecurity. CIC-IDS2017 Dataset. University of New Brunswick. https://www.unb.ca/cic/datasets/ids-2017.html",
    "Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). Isolation Forest. IEEE International Conference on Data Mining.",
    "Breiman, L. (2001). Random Forests. Machine Learning, 45, 5-32.",
    "NIST SP 800-94: Guide to Intrusion Detection and Prevention Systems.",
    "NIST SP 800-61 Rev. 2: Computer Security Incident Handling Guide.",
    "NIST SP 800-83 Rev. 1: Guide to Malware Incident Prevention and Handling.",
    "MITRE ATT&CK Framework. https://attack.mitre.org/",
    "CISA. Known Exploited Vulnerabilities Catalog; Zero Trust Maturity Model. https://www.cisa.gov/",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. JMLR, 12, 2825-2830.",
]


def _model_metrics() -> dict | None:
    path = settings.model_path / "model_info.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _placeholder_diagram(kind: str, out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.axis("off")
    boxes = {
        "architecture": ["Next.js Frontend", "FastAPI API", "ML Engines\nRF + IF + Rules", "SQLite/PostgreSQL", "RAG Assistant"],
        "pipeline": ["CSV Upload", "Header Mapping\n+ Cleaning", "Classify", "Anomaly +\nRules", "Risk Score", "Events /\nReports"],
        "charts": ["BENIGN", "BOT", "Anomalies", "High Risk"],
    }.get(kind, ["CyberGuard AI"])
    if kind == "charts":
        ax.bar(boxes, [62, 38, 14, 21], color=["#2e7d32", "#c62828", "#ffa726", "#8e24aa"])
        ax.axis("on")
        ax.set_ylabel("Flows (illustrative)")
        ax.set_title("Illustrative distribution (simulated sample)")
    else:
        for i, label in enumerate(boxes):
            x = i / len(boxes)
            ax.add_patch(plt.Rectangle((x + 0.01, 0.35), 1 / len(boxes) - 0.03, 0.3,
                                       facecolor="#e3f2fd", edgecolor="#1565c0"))
            ax.text(x + 0.5 / len(boxes), 0.5, label, ha="center", va="center", fontsize=8)
            if i < len(boxes) - 1:
                ax.annotate("", xy=(x + 1 / len(boxes) + 0.005, 0.5),
                            xytext=(x + 1 / len(boxes) - 0.015, 0.5),
                            arrowprops={"arrowstyle": "->"})
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_title("CyberGuard AI system diagram", fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def _metrics_chart(info: dict | None, out: Path) -> Path:
    m = (info or {}).get("metrics", {})
    labels = ["Accuracy", "Precision", "Recall", "F1"]
    values = [float(m.get(k, 0)) for k in ("accuracy", "precision", "recall", "f1")]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(labels, values, color=["#1565c0", "#00838f", "#6a1b9a", "#2e7d32"])
    ax.set_ylim(0, 1)
    ax.set_ylabel("Score (held-out simulated split)")
    ax.set_title("Random Forest holdout metrics (simulated CIC-IDS2017-style sample)")
    for i, v in enumerate(values):
        ax.text(i, v + 0.02, f"{v:.3f}", ha="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def _figures_for(info: dict | None, tmp: Path) -> dict[int, list[tuple[Path, str]]]:
    shots = settings.screenshots_path
    def shot(name: str) -> Path | None:
        f = shots / name
        return f if f.exists() else None
    figures: dict[int, list[tuple[Path, str]]] = {4: [
        (_placeholder_diagram("architecture", tmp / "fig_architecture.png"),
         "Layered system architecture"),
        (_placeholder_diagram("pipeline", tmp / "fig_pipeline.png"),
         "Multi-engine analysis pipeline"),
    ], 6: [(_metrics_chart(info, tmp / "fig_metrics.png"),
            "Held-out evaluation metrics on the simulated sample")]}
    landing = shot("01-landing.png")
    if landing:
        figures[1] = [(landing, "CyberGuard AI landing page")]
    chapter5 = [
        ("03-dashboard.png", "Security dashboard (SOC overview)"),
        ("04-traffic-analysis.png", "Network traffic analysis workspace"),
        ("05-investigations.png", "Threat investigation centre"),
        ("06-ai-assistant.png", "AI security assistant with cited sources"),
        ("10-model-lab.png", "Model lab: metrics, confusion matrix, feature importance"),
        ("12-system-health.png", "System health and real-time application-event stream"),
    ]
    figs5 = [(shot(n), c) for n, c in chapter5 if shot(n)]
    if figs5:
        figures[5] = figs5
    return figures


def _front_matter() -> list[tuple[str, list[str]]]:
    toc = ["Certificate", "Declaration", "Acknowledgement"] + \
          [f"Chapter {i}: {c['title']}" for i, c in enumerate(CHAPTERS, 1)] + ["References"]
    return [
        ("Certificate", [f"This is to certify that the project entitled \"{TITLE}\" submitted by {AUTHOR} "
                         f"is a record of bonafide work carried out under the guidance of {GUIDE} at {INSTITUTION}.",
                         "Guide signature: ______________________    Head of Department: ______________________"]),
        ("Declaration", [f"I, {AUTHOR}, declare that this project report is my original work, that simulated "
                         "sample data is clearly labelled as such wherever used, and that all external sources "
                         "are cited in the references."]),
        ("Acknowledgement", ["I thank my guide, faculty members, family and friends for their support, and the "
                             "open-source communities behind FastAPI, scikit-learn, Next.js and related tools."]),
        ("Table of Contents", toc),
    ]


def build_academic(fmt: str) -> Path:
    out = settings.report_path / f"CyberGuard_AI_Project_Report.{fmt}"
    info = _model_metrics()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        figures = _figures_for(info, tmp_path)
        if fmt == "pdf":
            _build_pdf(out, info, figures)
        elif fmt == "docx":
            _build_docx(out, info, figures)
        else:
            raise ValueError(f"Unsupported format: {fmt}")
    return out


def _metrics_table(info: dict | None) -> list[list[str]]:
    if not info:
        return [["Metric", "Value"], ["Status", "Model not trained yet; run training to populate real metrics."]]
    m = info.get("metrics", {})
    rows = [["Metric", "Value (held-out simulated split)"],
            ["Accuracy", str(m.get("accuracy"))], ["Precision (BOT)", str(m.get("precision"))],
            ["Recall (BOT)", str(m.get("recall"))], ["F1 (BOT)", str(m.get("f1"))],
            ["Confusion matrix [BENIGN, BOT]", str(m.get("confusion_matrix"))],
            ["Dataset", info.get("dataset", "")]]
    return rows


def _build_pdf(out: Path, info: dict | None, figures: dict[int, list[tuple[Path, str]]]) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                    Spacer, Table, TableStyle)
    from reportlab.lib import colors

    def style(name, size=12, leading=18, align=4, bold=False):  # align 4 = justify
        return ParagraphStyle(name, fontName="Times-Bold" if bold else "Times-Roman",
                              fontSize=size, leading=leading, alignment=align, spaceAfter=10)

    body, h1, h2, center = style("body"), style("h1", 16, 22, 1, True), style("h2", 13, 19, 0, True), style("c", 12, 18, 1)
    title_style = style("title", 20, 28, 1, True)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Times-Roman", 10)
        canvas.drawCentredString(A4[0] / 2, 0.6 * inch, f"CyberGuard AI  |  {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=1.5 * inch, rightMargin=inch,
                            topMargin=inch, bottomMargin=inch, title="CyberGuard AI Project Report")
    story = [Spacer(1, 1.6 * inch), Paragraph(TITLE, title_style), Spacer(1, 0.5 * inch),
             Paragraph(f"Submitted by {AUTHOR}", center), Paragraph(f"Under the guidance of {GUIDE}", center),
             Paragraph(INSTITUTION, center), PageBreak()]
    for heading, paras in _front_matter():
        story.append(Paragraph(heading, h1))
        for p in paras:
            story.append(Paragraph(p, body if heading != "Table of Contents" else center))
        story.append(PageBreak())
    for i, chapter in enumerate(CHAPTERS, 1):
        story.append(Paragraph(f"Chapter {i}: {chapter['title']}", h1))
        for j, (sec_title, text) in enumerate(chapter["sections"], 1):
            story.append(Paragraph(f"{i}.{j} {sec_title}", h2))
            story.append(Paragraph(text, body))
        if i == 6:
            story.append(Paragraph("Table 6.1: Model metrics (real, from model_info.json)", h2))
            table = Table([[Paragraph(str(c), body) for c in row] for row in _metrics_table(info)],
                          colWidths=[2.2 * inch, 3.6 * inch])
            table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                                       ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey)]))
            story.append(table)
            story.append(Spacer(1, 10))
        if "table" in chapter:
            caption, rows = chapter["table"]
            story.append(Paragraph(f"Table {i}.{2 if i == 6 else 1}: {caption}", h2))
            table = Table([[Paragraph(str(c), body) for c in row] for row in rows])
            table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                                       ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey)]))
            story.append(table)
            story.append(Spacer(1, 10))
        for j, (fig_path, caption) in enumerate(figures.get(i, []), 1):
            from PIL import Image as PILImage
            with PILImage.open(fig_path) as im:
                ratio = im.height / im.width
            story.append(Image(str(fig_path), width=5.4 * inch, height=5.4 * ratio * inch))
            story.append(Paragraph(f"Figure {i}.{j}: {caption}", center))
            story.append(Spacer(1, 8))
        story.append(PageBreak())
    story.append(Paragraph("References", h1))
    for ref in REFERENCES:
        story.append(Paragraph(ref, body))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def _build_docx(out: Path, info: dict | None, figures: dict[int, list[tuple[Path, str]]]) -> None:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt

    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.27), Inches(11.69)  # A4
    section.left_margin, section.right_margin = Inches(1.5), Inches(1)
    section.top_margin = section.bottom_margin = Inches(1)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    # Page-number field in footer
    footer_p = section.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_p.add_run()
    for tag, text in (("begin", None), (None, " PAGE "), ("end", None)):
        if text:
            instr = OxmlElement("w:instrText")
            instr.text = text
            run._r.append(instr)
        else:
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), tag)
            run._r.append(fld)

    def para(text, style=None, center=False, bold=False, size=12):
        p = doc.add_paragraph(style=style)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        r = p.add_run(text)
        r.font.name, r.font.size, r.bold = "Times New Roman", Pt(size), bold
        return p

    para(TITLE, center=True, bold=True, size=18)
    para(f"Submitted by {AUTHOR}", center=True)
    para(f"Under the guidance of {GUIDE}", center=True)
    para(INSTITUTION, center=True)
    doc.add_page_break()
    for heading, paras in _front_matter():
        para(heading, center=True, bold=True, size=16)
        for text in paras:
            para(text, center=(heading == "Table of Contents"))
        doc.add_page_break()
    for i, chapter in enumerate(CHAPTERS, 1):
        para(f"Chapter {i}: {chapter['title']}", center=True, bold=True, size=16)
        for j, (sec_title, text) in enumerate(chapter["sections"], 1):
            para(f"{i}.{j} {sec_title}", bold=True, size=13)
            para(text)
        tables = []
        if i == 6:
            tables.append(("Table 6.1: Model metrics (real, from model_info.json)", _metrics_table(info)))
        if "table" in chapter:
            tables.append((f"Table {i}.{2 if i == 6 else 1}: {chapter['table'][0]}", chapter["table"][1]))
        for caption, rows in tables:
            para(caption, bold=True, size=13)
            table = doc.add_table(rows=len(rows), cols=len(rows[0]))
            table.style = "Table Grid"
            for r_idx, row in enumerate(rows):
                for c_idx, cell in enumerate(row):
                    table.cell(r_idx, c_idx).text = str(cell)
        for j, (fig_path, caption) in enumerate(figures.get(i, []), 1):
            doc.add_picture(str(fig_path), width=Inches(5.4))
            para(f"Figure {i}.{j}: {caption}", center=True)
        doc.add_page_break()
    para("References", center=True, bold=True, size=16)
    for ref in REFERENCES:
        para(ref)
    doc.save(str(out))


if __name__ == "__main__":
    for fmt in ("pdf", "docx"):
        print(f"Wrote {build_academic(fmt)}")

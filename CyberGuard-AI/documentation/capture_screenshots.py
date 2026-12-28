"""Capture real UI screenshots of the running CyberGuard AI frontend.

Prereqs: backend on :8000 (seeded), frontend on :3000, Playwright chromium
installed in the backend venv (screenshot tooling only, not a runtime dep):
    backend/.venv/bin/pip install playwright==1.49.1
    backend/.venv/bin/playwright install chromium-headless-shell
    backend/.venv/bin/python documentation/capture_screenshots.py
"""
import json
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)
FRONTEND = "http://localhost:3000"
API = "http://localhost:8000/api/v1"

PAGES = [
    ("01-landing", "/", False),
    ("02-login", "/login", False),
    ("03-dashboard", "/dashboard", True),
    ("04-traffic-analysis", "/traffic", True),
    ("05-investigations", "/investigations", True),
    ("06-ai-assistant", "/assistant", True),
    ("07-anomaly-detection", "/anomaly", True),
    ("08-threat-intelligence", "/intelligence", True),
    ("09-event-explorer", "/events", True),
    ("10-model-lab", "/models", True),
    ("11-reports", "/reports", True),
    ("12-system-health", "/health", True),
]


def login_tokens() -> dict:
    req = urllib.request.Request(
        f"{API}/auth/login",
        data=json.dumps({"email": "admin@cyberguard.local",
                         "password": "CyberGuard@123"}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def main() -> None:
    tokens = login_tokens()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(FRONTEND, wait_until="networkidle")
        page.evaluate(
            """([a, r]) => {
                 localStorage.setItem('cyberguard_access_token', a);
                 localStorage.setItem('cyberguard_refresh_token', r);
               }""",
            [tokens["access_token"], tokens["refresh_token"]],
        )
        for name, route, _auth in PAGES:
            page.goto(f"{FRONTEND}{route}", wait_until="networkidle")
            page.wait_for_timeout(1800)  # charts/animations settle
            path = OUT / f"{name}.png"
            page.screenshot(path=str(path))
            print(f"{path.name}: {path.stat().st_size} bytes  ({page.title()})")
        browser.close()


if __name__ == "__main__":
    main()

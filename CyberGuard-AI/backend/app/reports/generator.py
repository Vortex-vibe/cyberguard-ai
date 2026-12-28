"""Analysis & investigation report generation (PDF via ReportLab,
DOCX via python-docx, charts via matplotlib)."""
from __future__ import annotations

import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from app.core.config import settings  # noqa: E402

RECOMMENDATIONS = [
    "Isolate hosts associated with BOT-classified or critical-risk flows pending investigation.",
    "Correlate flagged flows with DNS, proxy and authentication logs for the same time window.",
    "Block confirmed command-and-control destinations at the egress firewall/proxy.",
    "Review patching and credential hygiene on affected segments; force password resets if compromise is confirmed.",
    "Re-run analysis after remediation and compare BOT/anomaly counts to confirm the threat is cleared.",
    "Remember: metrics come from a model trained on simulated sample data; validate on real traffic before operational decisions.",
]


def _charts(summary: dict, out_dir: Path) -> list[Path]:
    paths = []
    # Classification bar
    fig, ax = plt.subplots(figsize=(5, 3.2))
    labels = ["BENIGN", "BOT"]
    values = [summary.get("benign", 0), summary.get("bot", 0)]
    ax.bar(labels, values, color=["#2e7d32", "#c62828"])
    ax.set_title("Classification distribution")
    ax.set_ylabel("Flows")
    for i, v in enumerate(values):
        ax.text(i, v, str(v), ha="center", va="bottom")
    fig.tight_layout()
    p = out_dir / "classification.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    paths.append(p)
    # Risk pie
    risk = summary.get("risk_distribution", {})
    levels = [k for k in ("low", "medium", "high", "critical") if risk.get(k, 0) > 0]
    if levels:
        fig, ax = plt.subplots(figsize=(4.6, 3.4))
        colors = {"low": "#66bb6a", "medium": "#ffa726", "high": "#ef5350", "critical": "#8e24aa"}
        ax.pie([risk[k] for k in levels], labels=levels, autopct="%1.1f%%",
               colors=[colors[k] for k in levels])
        ax.set_title("Risk level distribution")
        fig.tight_layout()
        p = out_dir / "risk.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        paths.append(p)
    return paths


def _sections(title: str, meta: dict, summary: dict, extra: list[tuple[str, str]]) -> list[tuple[str, str]]:
    risk = summary.get("risk_distribution", {})
    total = max(summary.get("total", 0), 1)
    explanation = (
        f"Of {summary.get('total', 0)} analysed flows, {summary.get('bot', 0)} "
        f"({summary.get('bot', 0) / total:.1%}) were classified BOT by the Random Forest engine and "
        f"{summary.get('anomalies', 0)} were flagged anomalous by the Isolation Forest engine. "
        "Risk levels combine the classifier label/confidence band, anomaly flag, deterministic rule "
        "hits and data-quality issues into a transparent points score (not a probability): "
        + ", ".join(f"{k}={risk.get(k, 0)}" for k in ("low", "medium", "high", "critical")) + ". "
        "Engines are reported separately so disagreements (for example BENIGN but anomalous) remain visible.")
    sections = [
        ("Report information",
         f"Title: {title}\nReport ID: {meta.get('id', 'n/a')}\nGenerated: {meta.get('date')}\n"
         f"Dataset/session: {meta.get('dataset', 'n/a')}\n"
         "Data note: training/sample data is deterministically simulated CIC-IDS2017-style data, "
         "clearly labelled as such; uploaded files are analysed as provided."),
        ("Summary",
         f"Total flows: {summary.get('total', 0)}\nBENIGN: {summary.get('benign', 0)}\n"
         f"BOT: {summary.get('bot', 0)}\nAnomalies: {summary.get('anomalies', 0)}"),
        ("Anomaly findings",
         f"{summary.get('anomalies', 0)} flow(s) were flagged by the Isolation Forest anomaly engine. "
         "An anomaly indicates deviation from typical training traffic, not proof of malice."),
        ("Risk factors",
         "Risk points come from: BOT label (40) + confidence band (5-20), anomaly flag (20), "
         "rule hits (2-15 each, capped at 30) and data-quality issues (2 each, capped at 10). "
         f"Distribution: {risk}."),
        ("AI explanation (extractive)", explanation),
    ]
    sections.extend(extra)
    sections.append(("Recommendations", "\n".join(f"- {r}" for r in RECOMMENDATIONS)))
    return sections


def build_report(fmt: str, title: str, meta: dict, summary: dict,
                 extra: list[tuple[str, str]] | None = None,
                 filename: str | None = None) -> Path:
    """Build a PDF or DOCX report into generated_reports/ and return its path."""
    meta = {**meta, "date": meta.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
    sections = _sections(title, meta, summary, extra or [])
    out_dir = settings.report_path
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    name = filename or f"cyberguard_report_{stamp}.{fmt}"
    path = out_dir / name
    with tempfile.TemporaryDirectory() as tmp:
        charts = _charts(summary, Path(tmp))
        if fmt == "pdf":
            _build_pdf(path, title, sections, charts)
        elif fmt == "docx":
            _build_docx(path, title, sections, charts)
        else:
            raise ValueError(f"Unsupported report format: {fmt}")
    return path


def _build_pdf(path: Path, title: str, sections: list[tuple[str, str]], charts: list[Path]) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=inch, rightMargin=inch,
                            topMargin=inch, bottomMargin=inch,
                            title=title, author="CyberGuard AI")
    story = [Paragraph("CyberGuard AI", styles["Title"]),
             Paragraph(title, styles["Heading1"]), Spacer(1, 12)]
    for heading, body in sections:
        story.append(Paragraph(heading, styles["Heading2"]))
        for para in body.split("\n"):
            if para.strip():
                story.append(Paragraph(para.replace("&", "&amp;"), styles["BodyText"]))
        story.append(Spacer(1, 8))
        if heading == "Summary":
            for chart in charts:
                story.append(Image(str(chart), width=4.6 * inch, height=3.0 * inch))
                story.append(Spacer(1, 8))
    doc.build(story)


def _build_docx(path: Path, title: str, sections: list[tuple[str, str]], charts: list[Path]) -> None:
    from docx import Document
    from docx.shared import Inches

    doc = Document()
    doc.add_heading("CyberGuard AI", level=0)
    doc.add_heading(title, level=1)
    for heading, body in sections:
        doc.add_heading(heading, level=2)
        for para in body.split("\n"):
            if para.strip():
                doc.add_paragraph(para)
        if heading == "Summary":
            for chart in charts:
                doc.add_picture(str(chart), width=Inches(4.6))
    doc.save(str(path))


def safe_filename(title: str, fmt: str) -> str:
    base = "".join(c if c.isalnum() or c in "-_" else "_" for c in title)[:60].strip("_")
    return f"{base or 'cyberguard_report'}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}.{fmt}"


def file_size(path: str | os.PathLike) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0

"""Build the CyberGuard AI BCA presentation from the supplied DSU template.

Usage (from CyberGuard-AI/):
    python documentation/make_presentation.py

Requires python-pptx. Input template:
    documentation/BCA5_SEE_PPT_TEMPLATE.pptx
Output:
    generated_reports/CyberGuard_AI_Presentation.pptx
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "documentation" / "BCA5_SEE_PPT_TEMPLATE.pptx"
OUT = ROOT / "generated_reports" / "CyberGuard_AI_Presentation.pptx"
SHOTS = ROOT / "screenshots"
LIVE_SHOTS = ROOT / "generated_reports" / "live-preview"

NAVY = RGBColor(0x0B, 0x2C, 0x5C)
MIDNIGHT = RGBColor(0x0A, 0x1E, 0x3C)
CYAN = RGBColor(0x00, 0xA6, 0xD6)
LIGHT = RGBColor(0xE8, 0xF2, 0xFA)
GREY = RGBColor(0x44, 0x4A, 0x54)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
VIOLET = RGBColor(0x6D, 0x5B, 0xD6)
GREEN = RGBColor(0x1B, 0x8A, 0x5A)
AMBER = RGBColor(0xD9, 0x7A, 0x06)
RED = RGBColor(0xC0, 0x39, 0x2B)

STUDENT = "Ayush Kumar"
USN = "SCA24CA0009"
GUIDE = "Akancha Minz"
TOPIC = "CyberGuard AI – Intelligent Cybersecurity Threat Detection and Network Intelligence Platform"


def set_alpha(shape, alpha_percent: int) -> None:
    """Set solid-fill opacity (alpha_percent = opacity 0-100)."""
    try:
        srgb = shape.fill._xPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
        alpha = srgb.makeelement(qn("a:alpha"), {"val": str(alpha_percent * 1000)})
        srgb.append(alpha)
    except Exception:
        pass


def textbox(slide, x, y, w, h, text, size=20, bold=False, color=GREY,
            align=PP_ALIGN.LEFT, italic=False, font="Calibri"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.03)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.alignment = align
        p.space_after = Pt(4)
        p.line_spacing = 1.05
        for run in p.runs:
            run.font.name = font
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.italic = italic
            run.font.color.rgb = color
    return box


def bullets(slide, x, y, w, h, items, size=21, color=GREY, spacing=10):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        # item may contain **bold lead** marker
        if "**" in item:
            lead, rest = item.split("**", 1)[0], item.split("**", 1)[1]
            # format: **Lead:** rest  -> split again
            if "**" in rest:
                lead_text, rest_text = rest.split("**", 1)
                r0 = p.add_run(); r0.text = "•  "
                r1 = p.add_run(); r1.text = lead_text
                r2 = p.add_run(); r2.text = rest_text
                runs = [(r0, False), (r1, True), (r2, False)]
            else:
                r = p.add_run(); r.text = "•  " + item.replace("**", "")
                runs = [(r, False)]
        else:
            r = p.add_run(); r.text = "•  " + item
            runs = [(r, False)]
        p.space_after = Pt(spacing)
        p.line_spacing = 1.08
        for run, bold in runs:
            run.font.name = "Calibri"
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = NAVY if bold else color
    return box


def shape(slide, kind, x, y, w, h, fill, line=CYAN, line_width=1.25):
    sp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line; sp.line.width = Pt(line_width)
    sp.shadow.inherit = False
    return sp


def card(slide, x, y, w, h, title, body, title_color=NAVY, fill=LIGHT):
    sp = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, CYAN, 1.0)
    try:
        sp.adjustments[0] = 0.08
    except Exception:
        pass
    textbox(slide, x + 0.18, y + 0.12, w - 0.36, 0.45, title, 19, True, title_color, PP_ALIGN.CENTER)
    textbox(slide, x + 0.18, y + 0.58, w - 0.36, h - 0.7, body, 15.5, False, GREY, PP_ALIGN.CENTER)
    return sp


def arrow(slide, x1, y1, x2, y2, color=NAVY, width=2.25):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    ln = conn.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "arrow", "w": "med", "len": "med"})
    ln.append(tail)
    conn.shadow.inherit = False
    return conn


def flow_box(slide, x, y, w, h, text, fill=LIGHT, color=NAVY, size=15, bold=True):
    sp = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, NAVY, 1.25)
    try:
        sp.adjustments[0] = 0.12
    except Exception:
        pass
    tf = sp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = PP_ALIGN.CENTER
    for run in p.runs:
        run.font.name = "Calibri"; run.font.size = Pt(size)
        run.font.bold = bold; run.font.color.rgb = color
    return sp


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def delete_shape(sh):
    sh._element.getparent().remove(sh._element)


def new_content_slide(prs, number, title, note=""):
    slide = prs.slides.add_slide(prs.slide_layouts[1])  # Title and Content (has DSU logos)
    for sh in list(slide.shapes):
        if not sh.is_placeholder:
            continue
        ptype = sh.placeholder_format.type
        name = sh.name.lower()
        if "footer" in name:
            sh.text_frame.text = "SCA,DSU"
            for p in sh.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(12); r.font.color.rgb = GREY
        elif "slide number" in name:
            sh.text_frame.text = str(number)
            for p in sh.text_frame.paragraphs:
                p.alignment = PP_ALIGN.RIGHT
                for r in p.runs:
                    r.font.size = Pt(12); r.font.color.rgb = GREY
        elif "title" in name:
            delete_shape(sh)
        else:
            delete_shape(sh)
    textbox(slide, 0.92, 1.02, 11.5, 0.65, title, 32, True, NAVY)
    textbox(slide, 5.42, 7.03, 2.5, 0.32, "SCA,DSU", 12, False, GREY, PP_ALIGN.CENTER)
    textbox(slide, 11.95, 7.03, 0.85, 0.32, str(number), 12, False, GREY, PP_ALIGN.RIGHT)
    shape(slide, MSO_SHAPE.RECTANGLE, 0.95, 1.68, 2.1, 0.055, CYAN, None)
    if note:
        notes(slide, note)
    return slide


def add_table(slide, x, y, w, rows, col_widths, header=True, font_size=15, row_h=0.52):
    nrows, ncols = len(rows), len(rows[0])
    graphic = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(row_h * nrows))
    table = graphic.table
    for j, cw in enumerate(col_widths):
        table.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        table.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.text = str(val)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.09)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.fill.solid()
            if header and i == 0:
                cell.fill.fore_color.rgb = NAVY
            elif i % 2 == 0:
                cell.fill.fore_color.rgb = LIGHT
            else:
                cell.fill.fore_color.rgb = WHITE
            for p in cell.text_frame.paragraphs:
                p.line_spacing = 1.0
                for r in p.runs:
                    r.font.name = "Calibri"
                    r.font.size = Pt(font_size)
                    r.font.bold = bool(header and i == 0)
                    r.font.color.rgb = WHITE if (header and i == 0) else GREY
    return graphic


def screenshot(slide, path, x, y, w, caption):
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        h = w * im.height / im.width
    frame = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x - 0.05, y - 0.05, w + 0.1, h + 0.1, WHITE, NAVY, 1.5)
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    textbox(slide, x, y + h + 0.12, w, 0.4, caption, 15, True, NAVY, PP_ALIGN.CENTER)
    return h


def build() -> Path:
    prs = Presentation(str(TEMPLATE))

    # ---- Slide 1: title (keep campus background + logos, fix overlaps) ----
    s1 = prs.slides[0]
    for sh in list(s1.shapes):
        if sh.is_placeholder:
            delete_shape(sh)
        elif "Course Code" in sh.text_frame.text:
            sh.left, sh.top, sh.width, sh.height = Inches(3.30), Inches(0.10), Inches(6.55), Inches(0.58)
            for p in sh.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(16); r.font.bold = True
        elif "SEM BCA" in sh.text_frame.text:
            sh.text_frame.text = "5TH SEM BCA  -  SEE"
            sh.left, sh.top, sh.width, sh.height = Inches(4.92), Inches(0.76), Inches(3.5), Inches(0.4)
            for p in sh.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(16); r.font.bold = True
    panel = shape(s1, MSO_SHAPE.ROUNDED_RECTANGLE, 2.0, 1.72, 9.33, 4.72, MIDNIGHT, CYAN, 1.75)
    set_alpha(panel, 90)
    textbox(s1, 2.45, 1.92, 8.43, 0.4, "PROJECT STAGE II  •  SEE  •  5TH SEM BCA", 15, True, CYAN, PP_ALIGN.CENTER)
    textbox(s1, 2.45, 2.30, 8.43, 0.85, "CYBERGUARD AI", 48, True, WHITE, PP_ALIGN.CENTER)
    textbox(s1, 2.65, 3.18, 8.03, 0.95,
            "Intelligent Cybersecurity Threat Detection\nand Network Intelligence Platform",
            24, True, WHITE, PP_ALIGN.CENTER)
    textbox(s1, 2.45, 4.22, 8.43, 0.4, "“See Threats. Understand Risk. Stay Protected.”",
            16, False, CYAN, PP_ALIGN.CENTER, italic=True)
    shape(s1, MSO_SHAPE.RECTANGLE, 5.92, 4.72, 1.5, 0.04, CYAN, None)
    textbox(s1, 2.45, 4.88, 8.43, 0.85,
            f"Presented by: {STUDENT}   |   USN: {USN}\nGuide: {GUIDE}",
            19, True, WHITE, PP_ALIGN.CENTER)
    textbox(s1, 2.45, 5.78, 8.43, 0.62,
            "School of Computer Applications, Dayananda Sagar University\nLive: cyberguard-ai-dsu.vercel.app",
            14, False, WHITE, PP_ALIGN.CENTER)
    notes(s1, f"Good morning. I am {STUDENT}, USN {USN}. My project, guided by {GUIDE}, is CyberGuard AI, "
              "an intelligent cybersecurity threat detection and network intelligence platform, deployed live at cyberguard-ai-dsu.vercel.app.")

    # ---- Slide 2: index (keep as supplied) ----
    notes(prs.slides[1], "This is the flow of the presentation, from the project title to future scope, "
                         "with screenshots included under Results.")

    # Remove the two blank template content slides; we add our own.
    while len(prs.slides) > 2:
        slide_id = prs.slides._sldIdLst[-1]
        prs.part.drop_rel(prs.slides._sldIdLst.rId_of(slide_id) if hasattr(prs.slides._sldIdLst, "rId_of") else slide_id.rId)
        del prs.slides._sldIdLst[-1]

    n = 3
    # ---- 1. Title of the Project ----
    s = new_content_slide(prs, n, "1. Title of the Project",
                          "The title captures the three parts: cybersecurity, threat detection, and network intelligence.")
    n += 1
    card(s, 1.15, 2.05, 11.03, 1.55, "CYBERGUARD AI",
         "Intelligent Cybersecurity Threat Detection and Network Intelligence Platform")
    bullets(s, 1.35, 3.95, 10.7, 2.6, [
        "**Student:** " + f"{STUDENT}  •  USN: {USN}",
        "**Guide:** " + GUIDE,
        "**Course:** 23CA3601 – Project Stage II  •  5th Sem BCA, SEE",
        "**Domain:** Machine learning, network security and AI-assisted investigation",
        "**Live website:** https://cyberguard-ai-dsu.vercel.app",
    ], 21, spacing=12)

    # ---- 2. Introduction ----
    s = new_content_slide(prs, n, "2. Introduction",
                          "CyberGuard AI is deployed live with real data only: live traffic monitoring, four-engine CSV analysis, "
                          "a dual-theme SOC dashboard and an independent Gemini assistant.")
    n += 1
    bullets(s, 0.95, 1.95, 7.15, 4.7, [
        "**What it is:** a live Security Operations Centre (SOC) platform — cyberguard-ai-dsu.vercel.app.",
        "**Real data only:** no fake or sample output and no public demo login; a fresh site shows zero until real data arrives.",
        "**Live Traffic:** real HTTP requests analysed in real time over WebSocket, in the viewer's local timezone.",
        "**Four engines:** Random Forest, Isolation Forest, rules and transparent factor-listed risk scoring.",
        "**Gemini assistant:** answers any question — website, security, stored data or general — with cited sources.",
    ], 20, spacing=13)
    screenshot(s, LIVE_SHOTS / "clean-dashboard.png", 8.45, 2.0, 4.05, "Live SOC dashboard (5-tab sidebar)")

    # ---- 3. Technologies and Tools Used ----
    s = new_content_slide(prs, n, "3. Technologies and Tools Used",
                          "Next.js on Vercel, FastAPI on Render, scikit-learn ML, live Gemini assistant, private GitHub repo.")
    n += 1
    add_table(s, 0.95, 1.95, 11.43, [
        ["Layer", "Technologies and tools"],
        ["Frontend", "Next.js, React, TypeScript, Tailwind CSS, Framer Motion, Recharts, Lucide, TanStack Query, React Hook Form, Zod"],
        ["Backend", "Python, FastAPI, Pydantic, SQLAlchemy, Alembic, Uvicorn, JWT authentication, WebSockets"],
        ["Database", "SQLite on Render/local, PostgreSQL supported via Docker/environment, Redis optional with fallback"],
        ["Machine learning", "Scikit-learn Random Forest, Isolation Forest, Pandas, NumPy, Joblib"],
        ["AI / RAG", "Google Gemini API (live, independent assistant), 13-article knowledge base, TF-IDF retrieval, extractive fallback"],
        ["Reporting & testing", "ReportLab, python-docx, Matplotlib, Pytest (26), Vitest (13), Docker Compose"],
        ["Deployment", "Vercel frontend, Render backend, private GitHub repo, Google Search Console verified"],
    ], [2.55, 8.88], font_size=15, row_h=0.60)

    # ---- 4. Problem Statement ----
    s = new_content_slide(prs, n, "4. Problem Statement",
                          "Signature tools miss novel bot traffic, anomaly tools create unexplained alerts, and analysts need evidence.")
    n += 1
    bullets(s, 0.95, 1.95, 11.43, 3.1, [
        "**Signature-based tools** detect known attacks but miss new botnet variants and changed behaviour.",
        "**Anomaly detectors alone** raise alerts without enough explanation, causing false positives and alert fatigue.",
        "**Single-model outputs** hide uncertainty; analysts cannot see which signal produced a finding.",
        "**Manual investigation** across raw CSV files is slow and hard to audit; fake demo dashboards mislead users.",
    ], 20, spacing=11)
    card(s, 0.95, 5.48, 11.43, 1.18, "Problem to solve",
         "How can multiple independent detection engines be combined into one explainable, "
         "auditable platform that helps an analyst decide what needs attention first?")

    # ---- 5. Literature Survey ----
    s = new_content_slide(prs, n, "5. Literature Survey",
                          "The survey covers intrusion detection, Random Forest, Isolation Forest, CIC-IDS2017 and RAG guidance.")
    n += 1
    add_table(s, 0.8, 1.92, 11.73, [
        ["Study / source", "Key idea", "Limitation / gap"],
        ["NIST SP 800-94, IDS guide", "Signature vs anomaly detection families", "Guidance only; no integrated tool"],
        ["Breiman (2001), Random Forests", "Ensemble trees, feature importance", "Needs labelled training data"],
        ["Liu et al. (2008), Isolation Forest", "Isolates outliers by random partitioning", "False positives need tuning"],
        ["Sharafaldin et al. (2018), CIC-IDS2017", "Realistic labelled network flows", "Benchmark artefacts can inflate scores"],
        ["RAG + NIST / CISA / MITRE ATT&CK", "Grounded, cited security explanations", "Must not fabricate evidence"],
    ], [3.55, 4.35, 3.83], font_size=15.5, row_h=0.72)
    textbox(s, 0.95, 6.28, 11.43, 0.5,
            "Gap addressed: a hybrid, explainable platform that keeps each engine’s evidence separate.",
            18, True, NAVY, PP_ALIGN.CENTER)

    # ---- 6. Proposed Model ----
    s = new_content_slide(prs, n, "6. Proposed Model",
                          "Real live requests and uploaded CSV flows run through four engines; risk, events, investigations and reports follow.")
    n += 1
    flow_box(s, 0.75, 2.55, 2.05, 1.15, "User\n(Admin / Analyst / Viewer)", LIGHT)
    flow_box(s, 3.25, 2.55, 2.15, 1.15, "Next.js Frontend\n5 tabs, dark/light", LIGHT)
    flow_box(s, 5.85, 2.55, 2.15, 1.15, "FastAPI Backend\nJWT + RBAC + APIs", LIGHT)
    arrow(s, 2.80, 3.12, 3.25, 3.12); arrow(s, 5.40, 3.12, 5.85, 3.12)
    # three engines
    flow_box(s, 8.55, 1.95, 3.95, 0.78, "Engine A: Random Forest  →  BENIGN / BOT", RGBColor(0xE3, 0xF2, 0xE8), GREEN, 14)
    flow_box(s, 8.55, 2.88, 3.95, 0.78, "Engine B: Isolation Forest  →  anomaly score", RGBColor(0xFF, 0xF1, 0xDE), AMBER, 14)
    flow_box(s, 8.55, 3.81, 3.95, 0.78, "Engine C: Rule Engine  →  triggered rules", RGBColor(0xFD, 0xE8, 0xE8), RED, 14)
    arrow(s, 8.00, 2.90, 8.55, 2.34); arrow(s, 8.00, 3.12, 8.55, 3.27); arrow(s, 8.00, 3.35, 8.55, 4.20)
    flow_box(s, 5.85, 5.05, 2.15, 1.0, "Transparent\nRisk Scoring", LIGHT)
    flow_box(s, 3.25, 5.05, 2.15, 1.0, "Database\nEvents + Records", LIGHT)
    flow_box(s, 0.75, 5.05, 2.05, 1.0, "Live SOC, Reports\nGemini Assistant", LIGHT)
    arrow(s, 10.52, 4.59, 7.60, 5.35); arrow(s, 5.85, 5.55, 5.40, 5.55); arrow(s, 3.25, 5.55, 2.80, 5.55)
    textbox(s, 8.55, 5.05, 3.95, 1.0,
            "Live Traffic + unlimited CSV.\nEach verdict shown separately.",
            16, True, NAVY, PP_ALIGN.CENTER)

    # ---- 7. System Workflow / DFD ----
    s = new_content_slide(prs, n, "7. System Workflow / DFD",
                          "Flowchart: login, upload, validation decision, cleaning, parallel engines, risk, events, investigation and report.")
    n += 1
    # top row
    flow_box(s, 0.65, 2.05, 1.85, 0.85, "Start\nLogin (JWT)", LIGHT, NAVY, 14)
    flow_box(s, 2.95, 2.05, 1.95, 0.85, "Upload traffic\nCSV file", LIGHT, NAVY, 14)
    diamond = shape(s, MSO_SHAPE.DIAMOND, 5.35, 1.82, 2.15, 1.32, RGBColor(0xFF, 0xF1, 0xDE), AMBER, 1.5)
    tf = diamond.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.text = "Valid schema\n& file?"; p.alignment = PP_ALIGN.CENTER
    for r in p.runs:
        r.font.name = "Calibri"; r.font.size = Pt(14); r.font.bold = True; r.font.color.rgb = NAVY
    flow_box(s, 7.95, 2.05, 2.05, 0.85, "Clean + map\n21 flow features", LIGHT, NAVY, 14)
    flow_box(s, 10.45, 2.05, 2.15, 0.85, "Store session\n& records (DB)", LIGHT, NAVY, 14)
    arrow(s, 2.50, 2.47, 2.95, 2.47); arrow(s, 4.90, 2.47, 5.35, 2.47)
    arrow(s, 7.50, 2.47, 7.95, 2.47); arrow(s, 10.00, 2.47, 10.45, 2.47)
    textbox(s, 7.52, 2.12, 0.45, 0.3, "Yes", 13, True, GREEN)
    # invalid branch
    flow_box(s, 5.55, 3.55, 1.75, 0.72, "Show error\n& re-upload", RGBColor(0xFD, 0xE8, 0xE8), RED, 13)
    arrow(s, 6.42, 3.14, 6.42, 3.55)
    textbox(s, 6.52, 3.18, 0.45, 0.3, "No", 13, True, RED)
    # engines row
    flow_box(s, 8.15, 3.95, 1.95, 0.85, "Random Forest\nBENIGN / BOT", RGBColor(0xE3, 0xF2, 0xE8), GREEN, 13)
    flow_box(s, 10.35, 3.95, 1.95, 0.85, "Isolation Forest\n+ Rule Engine", RGBColor(0xFF, 0xF1, 0xDE), AMBER, 13)
    arrow(s, 11.52, 2.90, 11.32, 3.95); arrow(s, 10.90, 3.35, 9.60, 3.95)
    # bottom row right to left
    flow_box(s, 8.15, 5.45, 1.95, 0.85, "Risk score\n+ factors", LIGHT, NAVY, 14)
    flow_box(s, 5.75, 5.45, 1.95, 0.85, "Security events\n& dashboard", LIGHT, NAVY, 14)
    flow_box(s, 3.35, 5.45, 1.95, 0.85, "Investigation\n+ AI explanation", LIGHT, NAVY, 14)
    flow_box(s, 0.95, 5.45, 1.95, 0.85, "PDF / DOCX\nReport  •  End", LIGHT, NAVY, 14)
    arrow(s, 9.12, 4.80, 9.12, 5.45); arrow(s, 11.32, 4.80, 9.90, 5.70)
    arrow(s, 8.15, 5.87, 7.70, 5.87); arrow(s, 5.75, 5.87, 5.30, 5.87); arrow(s, 3.35, 5.87, 2.90, 5.87)
    textbox(s, 0.75, 6.48, 11.8, 0.4,
            "Also: real HTTP requests stream live (WebSocket) through the same rule + risk engine. Audit logs at every step.",
            15, True, NAVY, PP_ALIGN.CENTER)

    # ---- 8. Results: metrics ----
    s = new_content_slide(prs, n, "8. Results",
                          "Holdout metrics on labelled simulated data; deployed live and verified with real traffic and Gemini answers.")
    n += 1
    for i, (label, value) in enumerate([("Accuracy", "90.87%"), ("Precision", "91.29%"),
                                        ("Recall", "82.82%"), ("F1-score", "86.85%")]):
        x = 0.95 + i * 2.02
        card(s, x, 1.98, 1.82, 1.28, label, "")
        # enlarge value
        textbox(s, x + 0.1, 2.55, 1.62, 0.55, value, 25, True, NAVY, PP_ALIGN.CENTER)
    add_table(s, 9.25, 1.98, 3.13, [
        ["Confusion matrix", "Pred. BEN.", "Pred. BOT"],
        ["Actual BENIGN", "486", "23"],
        ["Actual BOT", "50", "241"],
    ], [1.35, 0.89, 0.89], font_size=13.5, row_h=0.5)
    bullets(s, 0.95, 3.55, 11.43, 3.2, [
        "**Dataset:** 4,000 deterministically simulated, clearly labelled CIC-IDS2017-style flows, 21 features, 80/20 stratified split.",
        "**Real data only:** no seeded/sample output; dashboard shows real live requests and uploaded flows only.",
        "**Verification:** 26 backend + 13 frontend tests passed, TypeScript clean, build succeeded (24 routes); 60,000-row CSV analysed.",
        "**Deployed live:** cyberguard-ai-dsu.vercel.app (Vercel + Render), Search Console verified, Gemini answering live.",
        "**Honest scope:** metrics validate the pipeline on simulated data; real CIC-IDS2017 upload is supported.",
    ], 17.5, spacing=7)

    # ---- Results screenshots ----
    s = new_content_slide(prs, n, "8. Results – Live SOC Dashboard",
                          "Clean 5-tab sidebar, real KPI cards, live traffic chart, threat donut and incident table. Real data only.")
    n += 1
    screenshot(s, LIVE_SHOTS / "clean-dashboard.png", 3.27, 1.88, 6.8, "Figure: Live dashboard with clean 5-tab sidebar")

    s = new_content_slide(prs, n, "8. Results – Dark & Light SOC Themes",
                          "Same real data in both themes; severity colours stay consistent. Charts adapt to the theme.")
    n += 1
    screenshot(s, LIVE_SHOTS / "theme-dark.png", 0.75, 2.0, 5.85, "Figure: Dark mode SOC dashboard")
    screenshot(s, LIVE_SHOTS / "theme-light.png", 6.75, 2.0, 5.85, "Figure: Light mode SOC dashboard")

    s = new_content_slide(prs, n, "8. Results – More Hub & Model Lab",
                          "Everything else lives in the More hub; Model Lab shows stored metrics with honest data labelling.")
    n += 1
    screenshot(s, LIVE_SHOTS / "clean-more.png", 0.75, 2.0, 5.85, "Figure: More hub — all tools, no clutter")
    screenshot(s, SHOTS / "10-model-lab.png", 6.75, 2.0, 5.85, "Figure: Model management and evaluation")

    # ---- 9. Conclusion ----
    s = new_content_slide(prs, n, "9. Conclusion",
                          "Limitations, stated honestly: simulated labelled training data, BENIGN/BOT only, live traffic is server HTTP not LAN capture, no firewall blocking, free hosting sleeps when idle.")
    n += 1
    bullets(s, 0.95, 2.0, 11.43, 4.4, [
        "**Deployed live:** cyberguard-ai-dsu.vercel.app — Vercel frontend, Render backend, private GitHub, Search Console verified.",
        "**Real-time + real data:** live HTTP analysis over WebSocket, unlimited streaming CSV, no fake output, private admin.",
        "**Explainable detection:** four engines stay separate, with factor-listed risk; actions are Flagged/Monitored/Allowed.",
        "**Clean SOC UI:** dual dark/light themes, 5-tab sidebar with More hub, Gemini assistant answering any question.",
        "**Verified:** 26 + 13 tests, production build, live login/traffic/Gemini checks on the deployed site.",
    ], 21, spacing=15)

    # ---- 10. Future Scope ----
    s = new_content_slide(prs, n, "10. Future Scope",
                          "Future work: real datasets, network sensor, firewall blocking, custom domain and model operations.")
    n += 1
    bullets(s, 0.95, 2.0, 11.43, 4.4, [
        "**Real-data validation:** train and test on the full CIC-IDS2017/2018 datasets; multi-class attack detection.",
        "**Network sensor:** Zeek/Suricata agent for true packet-level capture beyond server HTTP traffic.",
        "**Firewall integration:** move from Flagged/Monitored to actual blocking and quarantine actions.",
        "**Production hardening:** custom domain, always-on hosting, PostgreSQL + Redis, alerting (email/Slack).",
        "**Model operations:** drift monitoring, scheduled retraining, SIEM export and threat-intel feeds.",
    ], 21, spacing=15)

    # ---- Thank you ----
    s = new_content_slide(prs, n, "Thank You",
                          "Thank you. I welcome your questions.")
    textbox(s, 1.4, 2.25, 10.53, 1.0, "Questions & Discussion", 40, True, NAVY, PP_ALIGN.CENTER)
    textbox(s, 1.4, 3.55, 10.53, 1.5,
            f"{STUDENT}  •  {USN}\nGuide: {GUIDE}\nSchool of Computer Applications, Dayananda Sagar University",
            21, False, GREY, PP_ALIGN.CENTER)
    textbox(s, 1.4, 5.35, 10.53, 0.6, "CyberGuard AI – See Threats. Understand Risk. Stay Protected.",
            18, True, CYAN, PP_ALIGN.CENTER, italic=True)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"Wrote {OUT} with {len(prs.slides)} slides")
    return OUT


if __name__ == "__main__":
    build()

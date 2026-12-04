"""
Compile AFE_PRD_001_Complete_Engineering_Learning_Guide.md into a richly formatted,
textbook-grade ReportLab PDF:
  AFE-PRD-001/reports/final/learning_guide/AFE_PRD_001_Complete_Engineering_Learning_Guide.pdf

Features:
  - Registers DejaVu Sans / DejaVu Sans Mono from Matplotlib so all Greek & math symbols render cleanly.
  - Renders display LaTeX $$...$$ equations via Matplotlib mathtext into crisp 300-DPI formula graphics.
  - Parses Markdown headings, callouts, bullets, numbered lists, code blocks, tables (wrapped cells + repeatRows),
    and embedded PNG figures cleanly.
  - Two-pass BaseDocTemplate with live Table of Contents + running Header + Page X of Y Footer.
"""
import os
import re
import hashlib
from xml.sax.saxutils import escape
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image as PILImage

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image,
    Table, TableStyle, PageBreak, CondPageBreak, KeepTogether, ListFlowable, ListItem
)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
GUIDE_DIR = os.path.join(ROOT, "documentation", "learning_guide")
MD_PATH = os.path.join(GUIDE_DIR, "AFE_PRD_001_Complete_Engineering_Learning_Guide.md")
PDF_PATH = os.path.join(GUIDE_DIR, "AFE_PRD_001_Complete_Engineering_Learning_Guide.pdf")
EQ_DIR = os.path.join(GUIDE_DIR, "figures", "_equations")
os.makedirs(EQ_DIR, exist_ok=True)

NAVY = colors.HexColor("#1B365D")
BLUE = colors.HexColor("#2B6CB0")
TEAL = colors.HexColor("#0D9488")
RED = colors.HexColor("#C53030")
AMBER = colors.HexColor("#B7791F")
GREEN = colors.HexColor("#276749")
SLATE = colors.HexColor("#4A5568")
DARK = colors.HexColor("#1A202C")
BORDER = colors.HexColor("#CBD5E0")
TINT_BLUE = colors.HexColor("#EBF8FF")
TINT_WARN = colors.HexColor("#FFFBEB")
TINT_ROW = colors.HexColor("#F7FAFC")
TINT_EQ = colors.HexColor("#F8FAFC")


def register_fonts():
    fdir = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    pdfmetrics.registerFont(TTFont("DV", os.path.join(fdir, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DV-Bold", os.path.join(fdir, "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("DV-Italic", os.path.join(fdir, "DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFont(TTFont("DV-BoldItalic", os.path.join(fdir, "DejaVuSans-BoldOblique.ttf")))
    pdfmetrics.registerFont(TTFont("DVM", os.path.join(fdir, "DejaVuSansMono.ttf")))
    pdfmetrics.registerFont(TTFont("DVM-Bold", os.path.join(fdir, "DejaVuSansMono-Bold.ttf")))
    registerFontFamily("DV", normal="DV", bold="DV-Bold", italic="DV-Italic", boldItalic="DV-BoldItalic")
    registerFontFamily("DVM", normal="DVM", bold="DVM-Bold")


def tex_to_unicode(s: str) -> str:
    """Convert inline TeX math expression inside $...$ into clean ReportLab-safe Unicode XML."""
    s = s.strip()
    repl = [
        (r"\qquad", "  "), (r"\quad", " "), (r"\,", " "), (r"\!", ""),
        (r"\left", ""), (r"\right", ""),
        (r"\implies", "⇒"), (r"\Rightarrow", "⇒"), (r"\iff", "⇔"), (r"\to", "→"),
        (r"\leq", "≤"), (r"\\le(?![a-zA-Z])", "≤"),
        (r"\geq", "≥"), (r"\\ge(?![a-zA-Z])", "≥"),
        (r"\approx", "≈"), (r"\neq", "≠"), (r"\\ne(?![a-zA-Z])", "≠"),
        (r"\pm", "±"), (r"\times", "×"), (r"\cdot", "·"), (r"\infty", "∞"),
        (r"\Omega", "Ω"), (r"\omega", "ω"), (r"\mu", "µ"), (r"\Delta", "Δ"),
        (r"\delta", "δ"), (r"\Sigma", "Σ"), (r"\sigma", "σ"), (r"\lambda", "λ"),
        (r"\phi", "φ"), (r"\angle", "∠"), (r"\pi", "π"), (r"\beta", "β"),
        (r"\theta", "θ"), (r"\epsilon", "ε"), (r"\circ", "°"),
        (r"\ll", "≪"), (r"\gg", "≫"), (r"\det", "det"), (r"\max", "max"), (r"\min", "min"),
    ]
    for k, v in repl:
        if "(?!" in k:
            s = re.sub(k, v, s)
        else:
            s = s.replace(k, v)
    # Remove wrapper macros \mathrm{}, \text{}, \mathbf{}
    for _ in range(3):
        s = re.sub(r"\\(?:mathrm|text|mathbf)\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", s)
        s = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", s)
    # Clean remaining backslashes cleanly
    s = s.replace("\\", "")
    # Escape XML chars before injecting <sup> / <sub>
    s = escape(s)
    s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([A-Za-z0-9+\-])", r"<sup>\1</sup>", s)
    return s


def md_inline_to_xml(text: str) -> str:
    """Convert markdown bold/italic/code/links/inline-$math$ safely to ReportLab Paragraph XML."""
    # Protect inline code spans first
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) >= 2:
            inner = escape(part[1:-1])
            out.append(f'<font name="DVM" size="8.4" color="#1B365D">{inner}</font>')
            continue
        # Process inline $...$ math inside non-code segment
        m_parts = re.split(r"(\$[^$\n]+\$)", part)
        sub_out = []
        for mp in m_parts:
            if mp.startswith("$") and mp.endswith("$") and len(mp) > 2:
                sub_out.append(f'<i>{tex_to_unicode(mp[1:-1])}</i>')
            else:
                # Markdown links [label](url) -> styled label
                mp = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", mp)
                mp = escape(mp)
                mp = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", mp)
                mp = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", mp)
                sub_out.append(mp)
        out.append("".join(sub_out))
    return "".join(out)


def render_display_equation(tex: str):
    """Render display $$...$$ formula cleanly using Matplotlib mathtext -> 300 DPI PNG."""
    clean = tex.strip()
    clean = re.sub(r"\\implies", r"\\Rightarrow", clean)
    clean = re.sub(r"\\iff", r"\\Leftrightarrow", clean)
    clean = re.sub(r"\\text\{", r"\\mathrm{", clean)
    clean = re.sub(r"\\le(?![a-zA-Z])", r"\\leq", clean)
    clean = re.sub(r"\\ge(?![a-zA-Z])", r"\\geq", clean)
    clean = clean.replace(r"\qquad", r"\ \ \ \ ").replace(r"\quad", r"\ \ ").replace(r"\!", "")
    clean = clean.replace(r"\left", "").replace(r"\right", "")
    clean = re.sub(r"\\underbrace\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}_\{([^{}]+)\}", r"\1\ (= \2)", clean)
    # Split multi-equation comma lines only if excessively wide; matplotlib handles single-line cleanly
    h = hashlib.md5(clean.encode("utf-8")).hexdigest()[:12]
    out_png = os.path.join(EQ_DIR, f"eq_{h}.png")
    if not os.path.exists(out_png):
        fig = plt.figure(figsize=(8.0, 0.75), dpi=300)
        fig.patch.set_facecolor("#F8FAFC")
        try:
            t = fig.text(0.5, 0.5, f"${clean}$", ha="center", va="center", fontsize=11.5, color="#1B365D")
            fig.canvas.draw()
            bbox = t.get_window_extent(renderer=fig.canvas.get_renderer()).transformed(fig.dpi_scale_trans.inverted())
            w_in = max(bbox.width + 0.45, 2.5)
            h_in = max(bbox.height + 0.28, 0.45)
            plt.close(fig)
            fig = plt.figure(figsize=(w_in, h_in), dpi=300)
            fig.patch.set_facecolor("#F8FAFC")
            fig.text(0.5, 0.5, f"${clean}$", ha="center", va="center", fontsize=11.5, color="#1B365D")
            fig.savefig(out_png, dpi=300, facecolor="#F8FAFC")
            plt.close(fig)
        except Exception as e:
            plt.close("all")
            print(f"Fallback unicode eq for {clean[:40]}: {e}")
            return None
    im = PILImage.open(out_png)
    w_pt = im.width * 72.0 / 300.0
    h_pt = im.height * 72.0 / 300.0
    max_w = 6.3 * inch
    if w_pt > max_w:
        scale = max_w / w_pt
        w_pt *= scale
        h_pt *= scale
    img = Image(out_png, width=w_pt, height=h_pt)
    tbl = Table([[img]], colWidths=[6.5 * inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TINT_EQ),
        ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tbl


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_header_footer(num_pages)
            super().showPage()
        super().save()

    def draw_header_footer(self, page_count):
        page_num = self._pageNumber
        if page_num == 1:
            return
        w, h = letter
        self.saveState()
        self.setStrokeColor(BORDER)
        self.setLineWidth(0.6)
        self.line(0.75 * inch, h - 0.62 * inch, w - 0.75 * inch, h - 0.62 * inch)
        self.line(0.75 * inch, 0.58 * inch, w - 0.75 * inch, 0.58 * inch)
        self.setFont("DV-Bold", 7.8)
        self.setFillColor(NAVY)
        self.drawString(0.75 * inch, h - 0.52 * inch, "AFE-PRD-001: Complete Engineering Learning Guide")
        self.setFont("DV", 7.8)
        self.setFillColor(SLATE)
        self.drawRightString(w - 0.75 * inch, h - 0.52 * inch, "Option B Conditionally Frozen | HARDWARE-VERIFIED = NONE")
        self.drawString(0.75 * inch, 0.42 * inch, "HIOKI Technical & Product Development Internship Study Reference")
        self.drawRightString(w - 0.75 * inch, 0.42 * inch, f"Page {page_num} of {page_count}")
        self.restoreState()


class GuideDocTemplate(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            sname = flowable.style.name
            txt = flowable.getPlainText()
            if sname == "PartHeading":
                self.notify("TOCEntry", (0, txt, self.page))
            elif sname == "ChapterHeading":
                self.notify("TOCEntry", (1, txt, self.page))


def make_styles():
    styles = {}
    styles["Body"] = ParagraphStyle(
        "Body", fontName="DV", fontSize=9.3, leading=13.4, textColor=DARK,
        alignment=TA_LEFT, spaceAfter=5.5
    )
    styles["Bullet"] = ParagraphStyle(
        "Bullet", parent=styles["Body"], leftIndent=14, bulletIndent=4, spaceAfter=3.5
    )
    styles["TOCTitle"] = ParagraphStyle(
        "TOCTitle", fontName="DV-Bold", fontSize=16.5, leading=21, textColor=NAVY,
        spaceBefore=6, spaceAfter=8
    )
    styles["PartHeading"] = ParagraphStyle(
        "PartHeading", fontName="DV-Bold", fontSize=16.5, leading=21, textColor=NAVY,
        spaceBefore=6, spaceAfter=8
    )
    styles["ChapterHeading"] = ParagraphStyle(
        "ChapterHeading", fontName="DV-Bold", fontSize=13.5, leading=17.5, textColor=BLUE,
        spaceBefore=6, spaceAfter=8
    )
    styles["H3"] = ParagraphStyle(
        "H3", fontName="DV-Bold", fontSize=10.8, leading=14.2, textColor=NAVY,
        spaceBefore=9, spaceAfter=4, keepWithNext=True
    )
    styles["Caption"] = ParagraphStyle(
        "Caption", fontName="DV-Italic", fontSize=8.2, leading=11.0, textColor=SLATE,
        alignment=TA_CENTER, spaceBefore=3, spaceAfter=9
    )
    styles["TableHdr"] = ParagraphStyle(
        "TableHdr", fontName="DV-Bold", fontSize=7.8, leading=10.2, textColor=colors.white,
        alignment=TA_LEFT
    )
    styles["TableCell"] = ParagraphStyle(
        "TableCell", fontName="DV", fontSize=7.6, leading=10.0, textColor=DARK,
        alignment=TA_LEFT
    )
    styles["WarnBox"] = ParagraphStyle(
        "WarnBox", fontName="DV", fontSize=8.6, leading=12.2, textColor=DARK
    )
    styles["CoverTitle"] = ParagraphStyle(
        "CoverTitle", fontName="DV-Bold", fontSize=23, leading=28, textColor=NAVY, spaceAfter=10
    )
    styles["CoverSub"] = ParagraphStyle(
        "CoverSub", fontName="DV", fontSize=12.5, leading=17, textColor=BLUE, spaceAfter=14
    )
    styles["TOCH0"] = ParagraphStyle(
        "TOCH0", fontName="DV-Bold", fontSize=10.0, leading=14, leftIndent=0, firstLineIndent=0,
        textColor=NAVY, spaceBefore=6, spaceAfter=2
    )
    styles["TOCH1"] = ParagraphStyle(
        "TOCH1", fontName="DV", fontSize=9.0, leading=12.5, leftIndent=16, firstLineIndent=0,
        textColor=DARK, spaceBefore=1, spaceAfter=1
    )
    return styles


def build_table(rows_raw, styles):
    ncols = len(rows_raw[0])
    # Compute smart proportional widths based on 85th-percentile char length per column
    col_scores = []
    for c in range(ncols):
        lens = [len(re.sub(r"[`*$\[\]]", "", r[c])) if c < len(r) else 1 for r in rows_raw]
        col_scores.append(max(min(max(lens), 48), 8))
    tot = sum(col_scores)
    avail = 6.9 * inch
    widths = [max(avail * (s / tot), 0.55 * inch) for s in col_scores]
    # Re-normalize strictly to 6.9 inches
    wsum = sum(widths)
    widths = [w * (avail / wsum) for w in widths]

    data = []
    for r_idx, r in enumerate(rows_raw):
        st = styles["TableHdr"] if r_idx == 0 else styles["TableCell"]
        row_cells = []
        for c in range(ncols):
            val = r[c] if c < len(r) else ""
            row_cells.append(Paragraph(md_inline_to_xml(val), st))
        data.append(row_cells)

    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, TINT_ROW]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def split_md_table_row(row_s: str):
    """Split markdown table row on '|' only when outside $...$ and `...`."""
    inner = row_s.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|"):
        inner = inner[:-1]
    cells = []
    cur = []
    in_math = False
    in_code = False
    for ch in inner:
        if ch == "`" and not in_math:
            in_code = not in_code
        elif ch == "$" and not in_code:
            in_math = not in_math
        if ch == "|" and not in_math and not in_code:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    cells.append("".join(cur).strip())
    return cells


def parse_markdown_to_flowables(md_text, styles):
    flowables = []
    lines = md_text.splitlines()
    i = 0
    n = len(lines)
    # Skip top title block before Part I because cover page covers it
    while i < n and not lines[i].startswith("# PART I"):
        i += 1

    while i < n:
        ln = lines[i]
        s = ln.strip()

        if not s or s == "---":
            i += 1
            continue

        # Part heading (# PART ...) or unnumbered major # section (# Glossary, # Appendix)
        if s.startswith("# "):
            title = s[2:].strip()
            flowables.append(PageBreak())
            flowables.append(Paragraph(md_inline_to_xml(title), styles["PartHeading"]))
            # Navy accent bar
            bar = Table([[""]], colWidths=[6.9 * inch], rowHeights=[2.2])
            bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BLUE)]))
            flowables.append(bar)
            flowables.append(Spacer(1, 8))
            i += 1
            continue

        # Chapter heading (## Chapter ...)
        if s.startswith("## "):
            title = s[3:].strip()
            if title.startswith("Chapter "):
                flowables.append(PageBreak())
            else:
                flowables.append(CondPageBreak(1.8 * inch))
            flowables.append(Paragraph(md_inline_to_xml(title), styles["ChapterHeading"]))
            i += 1
            continue

        # H3 heading (### ...)
        if s.startswith("### "):
            flowables.append(Paragraph(md_inline_to_xml(s[4:].strip()), styles["H3"]))
            i += 1
            continue

        # Display equation $$...$$
        if s.startswith("$$"):
            eq_lines = [s]
            if not (s.endswith("$$") and len(s) > 4):
                i += 1
                while i < n and "$$" not in lines[i]:
                    eq_lines.append(lines[i])
                    i += 1
                if i < n:
                    eq_lines.append(lines[i])
            eq_raw = "\n".join(eq_lines).strip()
            eq_raw = eq_raw.strip("$").strip()
            eq_flow = render_display_equation(eq_raw)
            if eq_flow is not None:
                flowables.append(Spacer(1, 3))
                flowables.append(eq_flow)
                flowables.append(Spacer(1, 5))
            else:
                flowables.append(Paragraph(f"<b>{tex_to_unicode(eq_raw)}</b>", styles["Body"]))
            i += 1
            continue

        # Image: ![alt](path) + optional italic caption line below
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m_img:
            alt, rel_path = m_img.group(1), m_img.group(2)
            img_path = os.path.normpath(os.path.join(GUIDE_DIR, rel_path))
            cap_text = alt
            if i + 1 < n and lines[i + 1].strip().startswith("*") and lines[i + 1].strip().endswith("*"):
                cap_text = lines[i + 1].strip().strip("*")
                i += 1
            elif i + 2 < n and not lines[i + 1].strip() and lines[i + 2].strip().startswith("*") and lines[i + 2].strip().endswith("*"):
                cap_text = lines[i + 2].strip().strip("*")
                i += 2

            if os.path.exists(img_path):
                pil_im = PILImage.open(img_path)
                iw, ih = pil_im.size
                max_w = 6.7 * inch
                max_h = 4.25 * inch
                scale = min(max_w / iw, max_h / ih)
                rl_img = Image(img_path, width=iw * scale, height=ih * scale)
                cap_p = Paragraph(md_inline_to_xml(cap_text), styles["Caption"])
                flowables.append(KeepTogether([Spacer(1, 4), rl_img, cap_p]))
            else:
                print(f"WARNING: Missing image {img_path}")
            i += 1
            continue

        # Markdown Table
        if s.startswith("|"):
            tbl_lines = []
            while i < n and lines[i].strip().startswith("|"):
                row_s = lines[i].strip()
                # skip alignment separator |---|---:|
                if not re.match(r"^\|[\s:\-|]+\|$", row_s):
                    cells = split_md_table_row(row_s)
                    tbl_lines.append(cells)
                i += 1
            if tbl_lines:
                flowables.append(Spacer(1, 3))
                flowables.append(build_table(tbl_lines, styles))
                flowables.append(Spacer(1, 7))
            continue

        # Blockquote / Callout
        if s.startswith(">"):
            q_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            q_txt = " ".join([q for q in q_lines if q and not q.startswith("[!")])
            if q_txt:
                p = Paragraph(md_inline_to_xml(q_txt), styles["WarnBox"])
                box_t = Table([[p]], colWidths=[6.8 * inch])
                box_t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), TINT_BLUE),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.0, BLUE),
                    ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                    ("LEFTPADDING", (0, 0), (-1, -1), 9),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                flowables.append(Spacer(1, 4))
                flowables.append(box_t)
                flowables.append(Spacer(1, 6))
            continue

        # Bulleted or numbered list items
        if re.match(r"^(\*|-|\d+\.)\s+", s):
            items = []
            while i < n and re.match(r"^(\*|-|\d+\.)\s+", lines[i].strip()):
                cur = lines[i].strip()
                m_b = re.match(r"^(\*|-|(\d+)\.)\s+(.*)$", cur)
                prefix = f"<b>{m_b.group(2)}.</b> " if m_b.group(2) else "• "
                body_part = m_b.group(3)
                # collect wrapped continuation lines if indented
                i += 1
                while i < n and lines[i].startswith("  ") and lines[i].strip() and not re.match(r"^\s*(\*|-|\d+\.)\s+", lines[i]):
                    body_part += " " + lines[i].strip()
                    i += 1
                items.append(Paragraph(prefix + md_inline_to_xml(body_part), styles["Bullet"]))
            flowables.extend(items)
            flowables.append(Spacer(1, 3))
            continue

        # Regular paragraph
        p_lines = [s]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (not nxt or nxt == "---" or nxt.startswith("#") or nxt.startswith("|")
                    or nxt.startswith("$$") or nxt.startswith("![") or nxt.startswith(">")
                    or re.match(r"^(\*|-|\d+\.)\s+", nxt)):
                break
            p_lines.append(nxt)
            i += 1
        flowables.append(Paragraph(md_inline_to_xml(" ".join(p_lines)), styles["Body"]))

    return flowables


def make_cover_page(styles):
    story = []
    story.append(Spacer(1, 0.55 * inch))
    badge = Table([["HIOKI TECHNICAL INTERNSHIP PREPARATION  |  PRECISION ANALOG ENGINEERING GUIDE"]],
                  colWidths=[6.9 * inch])
    badge.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), "DV-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(badge)
    story.append(Spacer(1, 0.45 * inch))

    story.append(Paragraph("AFE-PRD-001", styles["CoverTitle"]))
    story.append(Paragraph("Complete Engineering Learning Guide", styles["CoverTitle"]))
    story.append(Paragraph("Wideband Precision Differential Analog Front End — First Principles, Component Design, Multiloop Stability, Audits & Interview Mastery", styles["CoverSub"]))

    bar = Table([[""]], colWidths=[6.9 * inch], rowHeights=[3.5])
    bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEAL)]))
    story.append(bar)
    story.append(Spacer(1, 0.32 * inch))

    meta = [
        ["Document Attribute", "Project Specification & Final Closure Baseline"],
        ["Target Reader", "3rd-Year B.Tech Electrical Engineering Student (HIOKI Internship Prep)"],
        ["Architecture Selected", "Option B: 3x OPA211 INA + Active Guard + Unified OPA828 U4 Buffer (G10/100/1000)"],
        ["Power & Calibration ECOs", "±14.5 V / +5.0 V Split LT3045/LT3094 + AD5542A Bipolar Cal + REF_BUF 1 MHz Fix"],
        ["Design Freeze Status", "Architecture conditionally frozen with documented deviations (CR-001, CR-002)"],
        ["Verified Coverage", "Parts I–VI (18 Chapters), 12 Custom Schematics/Plots + 9 Phase 14 SPICE Plots, 42 Q&As, 12 Exercises"],
    ]
    mt = Table([[Paragraph(md_inline_to_xml(a), styles["TableHdr" if r == 0 else "TableCell"]),
                 Paragraph(md_inline_to_xml(b), styles["TableHdr" if r == 0 else "TableCell"])]
                for r, (a, b) in enumerate(meta)], colWidths=[2.0 * inch, 4.9 * inch])
    mt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, TINT_ROW]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(mt)
    story.append(Spacer(1, 0.35 * inch))

    warn_txt = (
        "<b>HONEST VERIFICATION DISCLAIMER (HARDWARE-VERIFIED = NONE):</b><br/>"
        "No physical PCB prototype has been built or lab-tested yet. All electrical results in this learning guide "
        "derive strictly from ngspice-46 simulation (TI/ADI macromodels), analytical first-principles derivation, "
        "N=500 / N=1,000 SPICE Monte Carlo runs, and manufacturer datasheets. REQ-16 (THD) and REQ-20 (0–50 °C) remain "
        "<b>NOT VERIFIED</b> pending Rev 1 prototype hardware bench testing."
    )
    wt = Table([[Paragraph(warn_txt, styles["WarnBox"])]], colWidths=[6.9 * inch])
    wt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TINT_WARN),
        ("LINEBEFORE", (0, 0), (0, -1), 4.0, AMBER),
        ("BOX", (0, 0), (-1, -1), 0.8, AMBER),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(wt)
    story.append(PageBreak())
    return story


def build_pdf():
    register_fonts()
    styles = make_styles()
    md_text = open(MD_PATH, encoding="utf-8").read()

    doc = GuideDocTemplate(
        PDF_PATH,
        pagesize=letter,
        leftMargin=0.8 * inch,
        rightMargin=0.8 * inch,
        topMargin=0.82 * inch,
        bottomMargin=0.75 * inch,
        title="AFE-PRD-001: Complete Engineering Learning Guide",
        author="AFE-PRD-001 Engineering Team",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame])])

    story = []
    story.extend(make_cover_page(styles))
    story.append(Paragraph("Table of Contents", styles["TOCTitle"]))
    toc = TableOfContents()
    toc.levelStyles = [styles["TOCH0"], styles["TOCH1"]]
    toc.dotsMinLevel = 0
    story.append(toc)
    story.extend(parse_markdown_to_flowables(md_text, styles))

    doc.multiBuild(story, canvasmaker=NumberedCanvas)
    print(f"PDF compiled cleanly: {PDF_PATH}")


if __name__ == "__main__":
    build_pdf()

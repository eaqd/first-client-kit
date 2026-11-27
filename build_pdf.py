"""Build first-client-kit.pdf from README.md (one source of truth). python build_pdf.py"""
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

HERE = Path(__file__).parent
FONTS = Path.home() / "Projects/faceless-animator/.claude/skills/faceless-animator/studio/fonts"
WIN = Path("C:/Windows/Fonts")
for name, path in {"M-Regular": WIN / "segoeui.ttf", "M-Bold": WIN / "segoeuib.ttf",
                   "M-SemiBold": FONTS / "Montserrat-600.ttf", "M-ExtraBold": FONTS / "Montserrat-800.ttf"}.items():
    pdfmetrics.registerFont(TTFont(name, str(path)))
pdfmetrics.registerFontFamily("M", normal="M-Regular", bold="M-Bold", italic="M-Regular", boldItalic="M-Bold")

NAVY, TEAL, INK, SOFT = colors.HexColor("#0E2048"), colors.HexColor("#14B89C"), colors.HexColor("#1B2333"), colors.HexColor("#5B6780")
BASE = ParagraphStyle("b", fontName="M-Regular", fontSize=10, leading=14.5, textColor=INK, alignment=TA_LEFT, spaceAfter=5)
H1 = ParagraphStyle("h1", parent=BASE, fontName="M-ExtraBold", fontSize=26, leading=30, textColor=NAVY, spaceAfter=8)
H2 = ParagraphStyle("h2", parent=BASE, fontName="M-ExtraBold", fontSize=15, leading=19, textColor=NAVY, spaceBefore=14, spaceAfter=6)
H3 = ParagraphStyle("h3", parent=BASE, fontName="M-Bold", fontSize=11.5, leading=15, textColor=TEAL, spaceBefore=8, spaceAfter=4)
NOTE = ParagraphStyle("n", parent=BASE, textColor=NAVY, backColor=colors.HexColor("#E6F7F3"), borderPadding=8,
                      spaceBefore=6, spaceAfter=12, leftIndent=4, rightIndent=4)
CELL = ParagraphStyle("c", parent=BASE, fontSize=8.6, leading=11.5, spaceAfter=0)
CELLH = ParagraphStyle("ch", parent=CELL, fontName="M-Bold", textColor=colors.white)


def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<link href="\2" color="#14B89C"><u>\1</u></link>', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", t)   # relative links: text only in the PDF
    t = re.sub(r"(?<![\"'>])(https?://[^\s<]+)", r'<link href="\1" color="#14B89C">\1</link>', t)
    return t


def table(rows):
    data = [[Paragraph(inline(c), CELLH if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    n = len(rows[0])
    widths = {3: [32 * mm, 88 * mm, 54 * mm], 2: [40 * mm, 134 * mm]}.get(n, None)
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6FB")]),
                           ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5DCE8")),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return t


def build():
    lines = (HERE / "README.md").read_text(encoding="utf-8").splitlines()
    story, i = [], 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln or ln.startswith("Download the PDF"):
            i += 1
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells):
                    rows.append(cells)
                i += 1
            story += [table(rows), Spacer(1, 8)]
            continue
        if ln.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i].lstrip("> ").strip())
                i += 1
            story.append(Paragraph(inline(" ".join(buf)), NOTE))
            continue
        if ln.startswith("# "):
            story.append(Paragraph(inline(ln[2:]), H1))
        elif ln.startswith("## "):
            story.append(Paragraph(inline(ln[3:]), H2))
        elif ln.startswith("### "):
            story.append(Paragraph(inline(ln[4:]), H3))
        elif re.match(r"^(- \[ \] |- |\d+\. )", ln):
            m = re.match(r"^(- \[ \] |- |(\d+)\. )(.*)", ln)
            text = m.group(3)
            while i + 1 < len(lines) and lines[i + 1].startswith("  ") and lines[i + 1].strip():   # wrapped continuation
                i += 1
                text += " " + lines[i].strip()
            mark = "□" if m.group(1) == "- [ ] " else (f"{m.group(2)}." if m.group(2) else "•")
            story.append(Paragraph(inline(text), ParagraphStyle("li", parent=BASE, leftIndent=14, bulletIndent=2),
                                   bulletText=mark))
        else:
            text = ln
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||>|- |\d+\. )", lines[i + 1]):
                i += 1
                text += " " + lines[i].strip()
            story.append(Paragraph(inline(text), BASE))
        i += 1

    def page(c, d):
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, A4[1] - 9 * mm, A4[0], 9 * mm, stroke=0, fill=1)
        c.setFillColor(TEAL)
        c.setFont("M-SemiBold", 7.5)
        c.drawString(18 * mm, A4[1] - 6 * mm, "THE FIRST CLIENT KIT  ·  AYOBAMI ERINLE  ·  SELF-SYSTEM STUDIO")
        c.setFillColor(SOFT)
        c.setFont("M-Regular", 7.5)
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Free to use and share (CC BY 4.0)  ·  page {d.page}")
        c.restoreState()

    out = HERE / "first-client-kit.pdf"
    SimpleDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm,
                      bottomMargin=18 * mm, title="The First Client Kit", author="Ayobami Erinle").build(story, onFirstPage=page, onLaterPages=page)
    return out


if __name__ == "__main__":
    print(build())

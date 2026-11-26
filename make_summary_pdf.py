"""make_summary_pdf.py - turns SUMMARY.md into the one-page SUMMARY.pdf the exercise asks for.

SUMMARY.md uses only '# title', '## heading', '- bullet' and plain paragraph lines. The font size is reduced step by
step until everything fits on ONE page; the script stops with an error if it cannot.

Edit SUMMARY.md (fill in the hours), then run from this folder:
  python make_summary_pdf.py
"""

import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

HERE = Path(__file__).resolve().parent
SOURCE, TARGET = HERE / "SUMMARY.md", HERE / "SUMMARY.pdf"


def read_blocks(path):
    """[('title'|'heading'|'para', text) or ('bullets', [text, ...])] from the markdown file."""
    blocks = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.rstrip()
        if not line:
            continue
        if line.startswith("## "):
            blocks.append(("heading", line[3:]))
        elif line.startswith("# "):
            blocks.append(("title", line[2:]))
        elif line.startswith("- "):
            if blocks and blocks[-1][0] == "bullets":
                blocks[-1][1].append(line[2:])
            else:
                blocks.append(("bullets", [line[2:]]))
        else:
            blocks.append(("para", line))
    return blocks


def story(blocks, size):
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=size, leading=size * 1.22)
    head = ParagraphStyle("head", parent=body, fontName="Helvetica-Bold", fontSize=size + 1.5, leading=(size + 1.5) * 1.25,
                          spaceBefore=size * 0.6, spaceAfter=size * 0.2)
    title = ParagraphStyle("title", parent=body, fontName="Helvetica-Bold", fontSize=size + 5, leading=(size + 5) * 1.2,
                           spaceAfter=size * 0.3)
    items = []
    for kind, content in blocks:
        if kind == "title":
            items.append(Paragraph(escape(content), title))
        elif kind == "heading":
            items.append(Paragraph(escape(content), head))
        elif kind == "para":
            items.append(Paragraph(escape(content), body))
        else:
            items.append(ListFlowable([ListItem(Paragraph(escape(t), body), leftIndent=10) for t in content],
                                      bulletType="bullet", start="\u2022", leftIndent=10, bulletFontSize=size))
    return items


def build(size):
    doc = SimpleDocTemplate(str(TARGET), pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                            topMargin=0.5 * inch, bottomMargin=0.5 * inch, title="U.S. Bridge exercise - summary",
                            author="M Nivetha")
    doc.build(story(read_blocks(SOURCE), size))
    return doc.page


def main():
    size = 9.5
    while size >= 6.5:
        pages = build(size)
        if pages == 1:
            print(f"Wrote {TARGET} (1 page, font {size} pt)")
            return
        size -= 0.25
    sys.exit("SUMMARY.md is too long for one page even at 6.5 pt. Shorten it.")


if __name__ == "__main__":
    main()

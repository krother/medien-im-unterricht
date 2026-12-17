# /// script
# dependencies = ["reportlab"]
# ///
"""Create a double-sided PDF of flash cards from timeline.md.

Odd pages (front):  year in a huge font + description in a normal font.
Even pages (back):  description only, in a big font.

Print duplex with "flip on long edge" (landscape cards: pages are not mirrored).

Usage:  uv run make_cards.py [timeline.md] [timeline_cards.pdf]
"""
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A6, landscape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

PAGE = landscape(A6)  # change to e.g. landscape(A5) for bigger cards
MARGIN = 28
FONT, FONT_BOLD = "Helvetica", "Helvetica-Bold"


def read_cards(path):
    cards = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            year, text = line.split(";", 1)
            cards.append((year.strip(), text.strip()))
    return cards


def wrap(text, font, size, width):
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if stringWidth(trial, font, size) <= width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def fit(text, font, max_size, width, height, min_size=8):
    """Largest font size at which the wrapped text fits into the box."""
    size = max_size
    while size > min_size:
        lines = wrap(text, font, size, width)
        fits_width = all(stringWidth(l, font, size) <= width for l in lines)
        if fits_width and len(lines) * size * 1.25 <= height:
            break
        size -= 1
    return size, wrap(text, font, size, width)


def draw_text(c, lines, size, font, top, centered=True):
    """Draw lines starting at y=top; returns the y below the block."""
    c.setFont(font, size)
    w, _ = PAGE
    y = top
    for line in lines:
        y -= size
        c.drawCentredString(w / 2, y, line)
        y -= size * 0.25
    return y


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent / "timeline.md")
    out = sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent / "timeline_cards.pdf"
    w, h = PAGE
    box_w = w - 2 * MARGIN
    c = canvas.Canvas(str(out), pagesize=PAGE)
    c.setTitle("Zeitleiste Karten")

    for year, text in read_cards(src):
        # front: huge year, normal description
        year_size = 120  # shrink until the year fits on a single line
        while stringWidth(year, FONT_BOLD, year_size) > box_w:
            year_size -= 2
        year_lines = [year]
        block_h = len(year_lines) * year_size * 1.25
        c.setFillGray(0)
        y = draw_text(c, year_lines, year_size, FONT_BOLD, h - MARGIN - (h * 0.45 - block_h) / 2)
        size, lines = fit(text, FONT, 14, box_w, y - MARGIN - 10)
        draw_text(c, lines, size, FONT, y - 10)
        c.showPage()

        # back: description only, big font, vertically centered
        size, lines = fit(text, FONT_BOLD, 40, box_w, h - 2 * MARGIN)
        block_h = len(lines) * size * 1.25
        draw_text(c, lines, size, FONT_BOLD, h - (h - block_h) / 2)
        c.showPage()

    c.save()
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

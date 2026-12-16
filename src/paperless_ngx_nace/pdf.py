"""A plain PDF of a document's text, so Paperless can show files NDI returns no PDF for."""

from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF

# Enough for a readable preview; the document's content keeps all the text.
MAX_CHARS = 100_000
CUT_NOTE = "\n\n[Preview cut short. The full text is in the document's content.]"


def _font() -> Path | None:
    # ocrmypdf, a Paperless dependency, ships NotoSans; it covers far more than Latin-1.
    try:
        import ocrmypdf
    except ImportError:
        return None
    font = Path(ocrmypdf.__file__).parent / "data" / "NotoSans-Regular.ttf"
    return font if font.is_file() else None


def text_pdf(text: str, target: Path) -> Path:
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + CUT_NOTE
    # Tabs separate spreadsheet cells; control characters break the layout.
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text.replace("\t", "    ")) or " "
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(15, 15, 15)
    font = _font()
    if font:
        pdf.add_font("noto", fname=str(font))
        pdf.set_font("noto", size=10)
    else:
        pdf.set_font("helvetica", size=10)
        text = text.encode("latin-1", "replace").decode("latin-1")
    pdf.add_page()
    pdf.multi_cell(0, 5, text)
    pdf.output(str(target))
    return target

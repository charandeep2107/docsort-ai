import pytest
from docx import Document
from openpyxl import Workbook
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pypdf import PdfWriter

from backend.services.extract import extract, ocr_ready


def test_office(tmp_path):
    p = tmp_path / "sample.docx"
    doc = Document()
    doc.add_paragraph("resume")
    doc.save(p)
    assert extract(p)["text"] == "resume"
    p = p.with_suffix(".pptx")
    deck = Presentation()
    deck.slides.add_slide(deck.slide_layouts[0]).shapes.title.text = "slides"
    deck.save(p)
    assert extract(p)["text"] == "slides"
    p = p.with_suffix(".xlsx")
    book = Workbook()
    book.active.append(["bill", 123])
    book.save(p)
    assert "bill 123" in extract(p)["text"]
    p = p.with_suffix(".pdf")
    pdf = PdfWriter()
    pdf.add_blank_page(width=350, height=200)
    pdf.encrypt("sample")
    pdf.write(p)
    assert "Password" in extract(p)["issue"]
    p.write_bytes(b"bad")
    assert extract(p)["issue"]


@pytest.mark.skipif(not ocr_ready(), reason="OCR not installed")
@pytest.mark.parametrize("ext", ["pdf", "png", "tiff", "jpg"])
def test_ocr(tmp_path, ext):
    img = Image.new("RGB", (750, 180), "white")
    ImageDraw.Draw(img).text(
        (35, 60),
        "Certificate of completion",
        font=ImageFont.load_default(50),
        fill="black",
    )
    p = tmp_path / ("scan." + ext)
    img.save(p)
    from backend.services.extract import thumbnail

    assert thumbnail(p).startswith("data:image/jpeg;base64,")
    result = extract(p)
    assert "certificate" in result["text"].lower(), result

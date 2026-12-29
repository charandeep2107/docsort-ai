import re
import shutil
import zipfile
from collections import Counter
from itertools import islice

from langdetect import DetectorFactory, detect
from PIL import Image

DetectorFactory.seed = 1
import importlib.util
import os
from pathlib import Path

tessdata = Path(os.getenv("DOCSORT_RESOURCES", "resources")).resolve() / "tessdata"


def ocr_ready():
    return bool(
        shutil.which("tesseract")
        or (
            (tessdata / "eng.traineddata").is_file()
            and importlib.util.find_spec("tesserocr")
        )
    )


def extract(p, ocr=True):
    ext = p.suffix.lower()
    data = dict(
        text="", title="", language="unknown", keywords=[], dates=[], issue="", image=""
    )
    chunks = []

    def read(img):
        if ocr and shutil.which("tesseract"):
            import pytesseract

            return pytesseract.image_to_string(img, timeout=15)
        if ocr and ocr_ready():
            import tesserocr

            return tesserocr.image_to_text(
                img.convert("RGB"), path=str(tessdata), lang="eng"
            )
        data["issue"] = "OCR unavailable or disabled"
        return ""

    try:
        if p.stat().st_size > 64 * 1024**2:
            raise ValueError()
        if ext in (".docx", ".pptx", ".xlsx"):
            with zipfile.ZipFile(p) as z:
                if sum(a.file_size for a in z.infolist()) > 128 * 1024**2:
                    raise ValueError()
        if ext in (".txt", ".md", ".csv", ".markdown"):
            with p.open("rb") as file:
                chunks = [file.read(100000).decode("utf-8-sig", "replace")]
        elif ext == ".pdf":
            from pypdf import PdfReader

            pdf = PdfReader(p)
            if pdf.is_encrypted:
                return {**data, "issue": "Password protected"}
            data["title"] = str((pdf.metadata or {}).get("/Title", ""))
            for i, page in enumerate(islice(pdf.pages, 30)):
                text = page.extract_text() or ""
                if not text.strip() and i < 8 and ocr:
                    import pypdfium2 as pdfium

                    with pdfium.PdfDocument(p) as doc:
                        pg = doc[i]
                        text = read(
                            pg.render(scale=min(2, 2400 / max(pg.get_size()))).to_pil()
                        )
                chunks.append(text[:15000])
        elif ext == ".docx":
            from docx import Document

            d = Document(p)
            chunks = [a.text for a in d.paragraphs] + [
                c.text for t in d.tables for row in t.rows for c in row.cells
            ]
            data["title"] = d.core_properties.title or ""
        elif ext == ".pptx":
            from pptx import Presentation

            chunks = [
                a.text
                for sl in Presentation(p).slides
                for a in sl.shapes
                if a.has_text_frame
            ]
        elif ext == ".xlsx":
            import openpyxl

            book = openpyxl.load_workbook(p, read_only=True, data_only=True)
            chunks = [
                " ".join(str(c or "")[:100] for c in row)
                for sheet in book.worksheets[:5]
                for row in sheet.iter_rows(max_row=200, max_col=30, values_only=True)
            ]
            book.close()
        elif ext in (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"):
            with Image.open(p) as img:
                if img.width * img.height > 40000000:
                    raise ValueError()
                small = list(img.convert("L").resize((9, 8)).tobytes())
                data["image"] = hex(
                    sum(
                        1 << i
                        for i in range(72)
                        if i % 9 != 8 and small[i] > small[i + 1]
                    )
                )
                chunks = [read(img)]
        else:
            return {**data, "issue": "Unsupported format"}
    except Exception:
        data["issue"] = "Unreadable, damaged or over extraction limit"
    text = "\n".join(chunks).replace("\0", " ").strip()[:50000]
    if not text and not data["issue"]:
        data["issue"] = "No readable text"
    if len(text) > 25:
        try:
            data["language"] = detect(text[:2500])
        except Exception:
            pass
    words = re.findall(r"[^\W\d_]{4,}", text.lower())
    return {
        **data,
        "text": text,
        "title": (data["title"] or text.partition("\n")[0].strip("# "))[:100],
        "dates": re.findall(r"\b(?:19|20)\d\d(?:-\d\d-\d\d)?\b", text)[:8],
        "keywords": [k for k, n in Counter(words).most_common(8)],
    }


def thumbnail(path):
    """Return a bounded bitmap, never renderer-readable document markup."""
    import base64
    import io

    if path.stat().st_size > 64 * 1024**2:
        return ""
    try:
        if path.suffix.lower() == ".pdf":
            import pypdfium2 as pdfium

            with pdfium.PdfDocument(path) as doc:
                page = doc[0]
                img = (
                    page.render(scale=min(2, 900 / max(page.get_size())))
                    .to_pil()
                    .copy()
                )
        elif path.suffix.lower() in {
            ".png",
            ".jpg",
            ".jpeg",
            ".tiff",
            ".tif",
            ".webp",
            ".bmp",
        }:
            with Image.open(path) as source:
                if source.width * source.height > 40000000:
                    return ""
                source.thumbnail((900, 900))
                img = source.convert("RGB")
        else:
            return ""
        out = io.BytesIO()
        img.convert("RGB").save(out, format="JPEG", quality=82)
        return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode(
            "ascii"
        )
    except Exception:
        return ""

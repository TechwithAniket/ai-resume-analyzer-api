import io
from pathlib import Path
from pypdf import PdfReader

import io
from pypdf import PdfReader


def _extract_pages(reader: PdfReader) -> str:
    """Shared helper that pulls text safely from every page."""
    pages_text = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages_text).strip()


def extract_text_from_pdf(pdf_path) -> str:
    """Reads a PDF from disk (keeps local scripts working)."""
    reader = PdfReader(pdf_path)
    return _extract_pages(reader)


def extract_text_from_bytes(pdf_bytes: bytes) -> str:
    """Reads an uploaded PDF directly from RAM using io.BytesIO."""
    pdf_stream = io.BytesIO(pdf_bytes)
    reader = PdfReader(pdf_stream)
    return _extract_pages(reader)


# Only runs if you execute `python resume_parser.py` directly
if __name__ == "__main__":
    sample_pdf = next(Path("data/data/INFORMATION-TECHNOLOGY").glob("*.pdf"))
    print(f"Testing on: {sample_pdf.name}\n")
    print(extract_text_from_pdf(sample_pdf)[:500])
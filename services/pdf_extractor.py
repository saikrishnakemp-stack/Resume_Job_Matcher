"""PDF text extraction service powered by PyMuPDF (fitz)."""

from dataclasses import dataclass
import pymupdf  # PyMuPDF


@dataclass
class PDFExtractionResult:
    success: bool
    text: str
    page_count: int
    word_count: int
    char_count: int
    status: str  # 'success', 'low_text', 'scanned_warning', 'error'
    message: str


def is_valid_pdf_header(file_path: str) -> bool:
    """Verify the file begins with the standard %PDF- magic bytes."""
    try:
        with open(file_path, "rb") as f:
            header = f.read(1024)
        return b"%PDF-" in header
    except OSError:
        return False


def extract_text_from_pdf(file_path: str) -> PDFExtractionResult:
    """Extract readable text from a PDF file using PyMuPDF.

    Gracefully detects:
    - Corrupted or non-PDF files
    - Password-protected / encrypted PDFs
    - Scanned image-only PDFs where OCR may be required
    - Low-text PDFs that may have extraction gaps
    """
    if not is_valid_pdf_header(file_path):
        return PDFExtractionResult(
            success=False,
            text="",
            page_count=0,
            word_count=0,
            char_count=0,
            status="error",
            message="The uploaded file is not a valid PDF document. Please export your resume as a standard PDF and try again.",
        )

    doc = None
    try:
        doc = pymupdf.open(file_path)

        if doc.is_encrypted:
            return PDFExtractionResult(
                success=False,
                text="",
                page_count=0,
                word_count=0,
                char_count=0,
                status="error",
                message="This PDF is password-protected or encrypted. Please remove the password protection and re-upload.",
            )

        page_count = len(doc)
        if page_count == 0:
            return PDFExtractionResult(
                success=False,
                text="",
                page_count=0,
                word_count=0,
                char_count=0,
                status="error",
                message="The uploaded PDF contains no pages.",
            )

        page_texts = []
        image_count = 0
        for page in doc:
            page_texts.append(page.get_text("text") or "")
            image_count += len(page.get_images(full=False))

        full_text = "\n".join(page_texts).strip()
        # Normalize excessive blank lines while preserving section breaks
        lines = [line.strip() for line in full_text.splitlines()]
        cleaned_lines = []
        prev_empty = False
        for line in lines:
            if not line:
                if not prev_empty:
                    cleaned_lines.append("")
                prev_empty = True
            else:
                cleaned_lines.append(line)
                prev_empty = False
        cleaned_text = "\n".join(cleaned_lines).strip()

        char_count = len(cleaned_text)
        word_count = len(cleaned_text.split()) if cleaned_text else 0

        # Detect scanned / image-only PDFs
        if word_count < 15 or char_count < 50:
            ocr_hint = (
                "It appears to contain images rather than selectable text."
                if image_count > 0
                else "Almost no selectable text could be found."
            )
            return PDFExtractionResult(
                success=False,
                text=cleaned_text,
                page_count=page_count,
                word_count=word_count,
                char_count=char_count,
                status="scanned_warning",
                message=(
                    f"We could not extract sufficient text from this PDF ({word_count} words across "
                    f"{page_count} page(s)). {ocr_hint} If this is a scanned resume, OCR (Optical "
                    "Character Recognition) is required before analysis. Please upload a text-based "
                    "PDF exported directly from Word, Google Docs, or LaTeX."
                ),
            )

        if word_count < 60:
            return PDFExtractionResult(
                success=True,
                text=cleaned_text,
                page_count=page_count,
                word_count=word_count,
                char_count=char_count,
                status="low_text",
                message=(
                    f"Extracted {word_count} words across {page_count} page(s). Text volume is low — "
                    "if parts of your resume were created as images or graphics, they may have been skipped."
                ),
            )

        return PDFExtractionResult(
            success=True,
            text=cleaned_text,
            page_count=page_count,
            word_count=word_count,
            char_count=char_count,
            status="success",
            message=f"Successfully extracted {word_count} words across {page_count} page(s).",
        )

    except Exception:
        return PDFExtractionResult(
            success=False,
            text="",
            page_count=0,
            word_count=0,
            char_count=0,
            status="error",
            message="Failed to read the PDF file. It may be corrupted or use an unsupported format.",
        )
    finally:
        if doc is not None:
            doc.close()

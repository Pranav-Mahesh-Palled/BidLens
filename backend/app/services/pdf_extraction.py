from dataclasses import dataclass, field
import os
import re
import tempfile
import unicodedata
from fastapi import UploadFile
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.errors import BadRequestError, PayloadTooLargeError, UnprocessableDocumentError


PDF_MAGIC = b"%PDF-"
MIN_TOTAL_EXTRACTABLE_CHARS = 40
UPLOAD_CHUNK_BYTES = 64 * 1024


def conservative_normalize_text(text: str) -> str:
    """Apply conservative Unicode, punctuation, control-char, and whitespace normalization."""
    nfc = unicodedata.normalize("NFC", text)
    cleaned = (
        nfc.replace("\u00ad", "")  # soft hyphen
        .replace("\u00a0", " ")    # non-breaking space
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


async def read_upload_bounded(
    upload: UploadFile,
    max_bytes: int,
    label: str,
    chunk_size: int = UPLOAD_CHUNK_BYTES,
) -> bytes:
    """Read an uploaded file in bounded chunks, aborting immediately if max_bytes is exceeded."""
    chunks: list[bytes] = []
    total = 0
    try:
        while True:
            chunk = await upload.read(chunk_size)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                mb_limit = max(1, max_bytes // (1024 * 1024))
                raise PayloadTooLargeError(
                    f"{label} exceeds the {mb_limit} MB upload limit."
                )
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        await upload.close()


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str


@dataclass(frozen=True)
class ExtractedPDF:
    filename: str
    page_count: int
    pages: dict[int, str]
    total_chars: int
    normalized_pages: dict[int, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.normalized_pages and self.pages:
            object.__setattr__(
                self,
                "normalized_pages",
                {k: conservative_normalize_text(v) for k, v in self.pages.items()},
            )

    def format_page_labeled_text(self) -> str:
        blocks = []
        for page_num in sorted(self.pages.keys()):
            blocks.append(f"--- PAGE {page_num} ---\n{self.pages[page_num]}")
        return "\n\n".join(blocks)


def extract_pdf_pages(
    raw_bytes: bytes,
    filename: str,
    max_upload_bytes: int,
    max_pages: int,
    max_extracted_chars: int,
    content_type: str | None = None,
) -> ExtractedPDF:
    """Validate and extract 1-based raw and normalized page text from a searchable PDF."""
    safe_name = os.path.basename(filename or "document.pdf")
    if not safe_name.lower().endswith(".pdf"):
        raise BadRequestError(f"Unsupported file '{safe_name}'. Only .pdf files are accepted.")

    if content_type and content_type not in ("application/pdf", "application/octet-stream", "application/x-pdf"):
        raise BadRequestError(f"Unsupported MIME type '{content_type}' for '{safe_name}'. Upload a valid PDF.")

    if not raw_bytes:
        raise BadRequestError(f"Uploaded file '{safe_name}' is empty.")

    if len(raw_bytes) > max_upload_bytes:
        mb_limit = max_upload_bytes // (1024 * 1024)
        raise PayloadTooLargeError(f"File '{safe_name}' exceeds the {mb_limit} MB per-file limit.")

    if not raw_bytes.lstrip().startswith(PDF_MAGIC):
        raise BadRequestError(f"File '{safe_name}' does not have a valid PDF signature (%PDF-).")

    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(raw_bytes)
            tmp_path = tmp.name

        try:
            reader = PdfReader(tmp_path)
        except (PdfReadError, Exception) as exc:
            raise UnprocessableDocumentError(
                f"Could not parse '{safe_name}' as a readable PDF."
            ) from exc

        if reader.is_encrypted:
            raise UnprocessableDocumentError(
                f"PDF '{safe_name}' is password-protected or encrypted. Upload an unencrypted searchable PDF."
            )

        page_count = len(reader.pages)
        if page_count == 0:
            raise UnprocessableDocumentError(f"PDF '{safe_name}' contains zero pages.")
        if page_count > max_pages:
            raise PayloadTooLargeError(
                f"PDF '{safe_name}' has {page_count} pages, exceeding the {max_pages}-page limit."
            )

        pages: dict[int, str] = {}
        normalized_pages: dict[int, str] = {}
        total_chars = 0
        for idx, page in enumerate(reader.pages, start=1):
            raw_text = (page.extract_text() or "").strip()
            pages[idx] = raw_text
            normalized_pages[idx] = conservative_normalize_text(raw_text)
            total_chars += len(raw_text)

        if total_chars < MIN_TOTAL_EXTRACTABLE_CHARS:
            raise UnprocessableDocumentError(
                f"PDF '{safe_name}' appears to be scanned or image-only (no usable selectable text layer). "
                "BidLens MVP supports searchable PDFs only; OCR is out of scope."
            )

        if total_chars > max_extracted_chars:
            raise PayloadTooLargeError(
                f"Extracted text from '{safe_name}' ({total_chars:,} chars) exceeds the {max_extracted_chars:,} character limit."
            )

        return ExtractedPDF(
            filename=safe_name,
            page_count=page_count,
            pages=pages,
            total_chars=total_chars,
            normalized_pages=normalized_pages,
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

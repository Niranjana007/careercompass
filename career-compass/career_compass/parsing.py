"""Text extraction from uploaded resumes / job descriptions (PDF, DOCX, TXT, MD).

Extraction is best-effort: multi-column layouts, tables and text embedded in
images may be extracted out of order or not at all. The application always
shows the extracted text to the user for review and correction before any
analysis is run.
"""
from __future__ import annotations

import io
import re
import unicodedata
from pathlib import Path

SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".txt", ".md")
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB


class ParsingError(ValueError):
    """Raised when a document cannot be read. Message is safe to show to users."""


_BULLETS = "•●▪■◦○◆◇►▶➢➤✓✔·‣⁃∙"
_LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"}


def normalize_text(text: str) -> str:
    """Normalise whitespace, bullets and ligatures while preserving line structure."""
    if not text:
        return ""
    for lig, rep in _LIGATURES.items():
        text = text.replace(lig, rep)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace(" ", " ").replace("\t", " ")
    text = re.sub(f"[{re.escape(_BULLETS)}]", "-", text)
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    lines = [re.sub(r" {2,}", " ", ln).strip() for ln in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_pdf(data: bytes) -> str:
    try:
        import pymupdf  # PyMuPDF >= 1.24
    except ImportError:  # pragma: no cover - older installs
        import fitz as pymupdf  # type: ignore
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:  # noqa: BLE001 - library raises various types
        raise ParsingError("The PDF could not be opened. It may be corrupted or password-protected.") from exc
    with doc:
        if doc.needs_pass:
            raise ParsingError("The PDF is password-protected. Please upload an unlocked copy.")
        pages = [page.get_text("text", sort=True) for page in doc]
    return "\n".join(pages)


def _extract_docx(data: bytes) -> str:
    try:
        import docx  # python-docx
    except ImportError as exc:  # pragma: no cover
        raise ParsingError("DOCX support requires the 'python-docx' package.") from exc
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001
        raise ParsingError("The DOCX file could not be opened. Please check that it is a valid Word document.") from exc
    parts = [p.text for p in document.paragraphs]
    # Many resume templates put content in tables.
    for table in document.tables:
        for row in table.rows:
            cells = []
            for cell in row.cells:
                value = cell.text.strip()
                if value and value not in cells:
                    cells.append(value)
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _extract_plain(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            continue
        if encoding == "utf-16" and "\x00" in text:
            continue
        return text
    raise ParsingError("The text file encoding could not be determined.")  # pragma: no cover


def extract_text(data: bytes, filename: str) -> str:
    """Extract and normalise text from a document given its bytes and filename."""
    if not data:
        raise ParsingError("The file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ParsingError(f"The file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        raw = _extract_pdf(data)
    elif ext == ".docx":
        raw = _extract_docx(data)
    elif ext in (".txt", ".md"):
        raw = _extract_plain(data)
    elif ext == ".doc":
        raise ParsingError("Legacy .doc files are not supported. Please save the file as .docx or PDF.")
    else:
        raise ParsingError(f"Unsupported file type '{ext}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}.")
    text = normalize_text(raw)
    if len(text) < 30:
        raise ParsingError(
            "Very little text could be extracted. If this is a scanned/image-only PDF, "
            "OCR is not supported - please upload a text-based PDF, DOCX or TXT, or paste the text."
        )
    return text


def extract_text_from_path(path: Path | str) -> str:
    path = Path(path)
    return extract_text(path.read_bytes(), path.name)

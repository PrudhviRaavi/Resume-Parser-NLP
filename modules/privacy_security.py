"""
Privacy, Security & Local Data Management (Phase 10.7).

Provides safe filename sanitization, upload security validation (extension,
size, path-traversal prevention, and magic-byte checks), sensitive text
redaction for logs/errors, and transparent local data-retention metadata.
"""

import hashlib
import re
from pathlib import Path
from typing import Any, Dict


class PrivacySecurityError(Exception):
    """Raised when an uploaded file or filename fails security validation."""


ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

_UNSAFE_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")

DATA_RETENTION_POLICY: Dict[str, Any] = {
    "processing_mode": "100% local and offline",
    "external_network_calls": False,
    "persistent_database": False,
    "resume_disk_storage": "Uploaded resumes are processed in memory and are not persisted to disk.",
    "temporary_files": (
        "Optional local OCR uses ephemeral TemporaryDirectory storage that is deleted immediately "
        "after page processing."
    ),
    "cache_isolation": (
        "In-memory Streamlit caches are keyed by full file content bytes (and/or SHA-256 digest), "
        "preventing cross-resume data leakage."
    ),
    "export_privacy_default": "Shareable JSON, Markdown, and PDF exports redact personal contact fields by default.",
}


def sanitize_filename(file_name: str, default: str = "resume") -> str:
    """
    Strip path components and unsafe characters to prevent path traversal.
    """
    if not isinstance(file_name, str) or not file_name.strip():
        return default
    if "\x00" in file_name:
        raise PrivacySecurityError("Filename contains null bytes.")

    # Normalize Windows/POSIX separators and take only the basename
    base = Path(file_name.replace("\\", "/")).name
    if base in {"", ".", ".."}:
        raise PrivacySecurityError("Invalid filename.")

    cleaned = _UNSAFE_FILENAME_CHARS.sub("_", base).strip("._")
    return cleaned or default


def compute_content_digest(data: bytes) -> str:
    """Return full SHA-256 hex digest for cache isolation without storing raw text."""
    return hashlib.sha256(data).hexdigest()


def validate_upload_security(
    file_name: str,
    file_bytes: bytes,
    max_size_bytes: int = MAX_UPLOAD_BYTES,
) -> Dict[str, Any]:
    """
    Validate extension, size, filename safety, and magic bytes for PDF/DOCX uploads.
    """
    safe_name = sanitize_filename(file_name)
    if not file_bytes:
        raise PrivacySecurityError("The uploaded file is empty.")
    if len(file_bytes) > max_size_bytes:
        raise PrivacySecurityError(f"File size exceeds the {max_size_bytes // (1024 * 1024)} MB limit.")

    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise PrivacySecurityError("Unsupported file format. Only .pdf and .docx files are allowed.")

    if ext == ".pdf" and not file_bytes.lstrip().startswith(b"%PDF-"):
        raise PrivacySecurityError("File does not have a valid PDF header (%PDF-).")
    if ext == ".docx" and not file_bytes.startswith(b"PK\x03\x04"):
        raise PrivacySecurityError("File does not have a valid DOCX (ZIP) header.")

    digest = compute_content_digest(file_bytes)
    return {
        "safe_filename": safe_name,
        "extension": ext,
        "size_bytes": len(file_bytes),
        "sha256_prefix": digest[:12],
    }


def redact_sensitive_text(text: str) -> str:
    """Redact emails and phone numbers from diagnostic/log strings."""
    if not isinstance(text, str):
        return ""
    masked = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    masked = _PHONE_RE.sub("[REDACTED_PHONE]", masked)
    return masked

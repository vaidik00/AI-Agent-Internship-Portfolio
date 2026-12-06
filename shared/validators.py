"""Common file and input validation helpers."""

from pathlib import Path
from typing import Iterable, Tuple


def validate_uploaded_file(
    filename: str,
    file_size_bytes: int,
    allowed_extensions: Iterable[str],
    max_size_mb: int = 10,
) -> Tuple[bool, str]:
    """Validate an uploaded file's extension and size.

    Returns:
        (is_valid, error_message)
    """
    if not filename:
        return False, "No filename provided."

    ext = Path(filename).suffix.lower()
    allowed = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in allowed_extensions}
    if ext not in allowed:
        return False, f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(allowed))}."

    if file_size_bytes <= 0:
        return False, "The uploaded file is empty (0 bytes)."

    max_bytes = max_size_mb * 1024 * 1024
    if file_size_bytes > max_bytes:
        return False, f"File size exceeds the {max_size_mb} MB limit."

    return True, ""

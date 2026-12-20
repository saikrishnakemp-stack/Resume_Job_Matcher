"""Secure temporary file upload handling service."""

import os
import uuid
from contextlib import contextmanager
from typing import Generator, Tuple
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


def allowed_file(filename: str, allowed_extensions: set[str]) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def validate_upload(
    file_storage: FileStorage | None,
    allowed_extensions: set[str],
    max_bytes: int,
) -> Tuple[bool, str, str]:
    """Validate uploaded file presence, extension, and size.

    Returns: (is_valid, error_message, sanitized_display_filename)
    """
    if file_storage is None or not file_storage.filename:
        return False, "Please select a PDF resume file to upload.", ""

    display_name = secure_filename(file_storage.filename)
    if not display_name:
        return False, "Invalid filename. Please rename your PDF and try again.", ""

    if not allowed_file(display_name, allowed_extensions):
        return False, "Only PDF files (.pdf) are allowed.", display_name

    # Check actual stream size safely
    stream = file_storage.stream
    current_pos = stream.tell()
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(current_pos)

    if size == 0:
        return False, "The uploaded PDF file is empty.", display_name

    if size > max_bytes:
        max_mb = round(max_bytes / (1024 * 1024), 1)
        return False, f"File exceeds the maximum allowed size of {max_mb} MB.", display_name

    return True, "", display_name


@contextmanager
def temporary_pdf_upload(
    file_storage: FileStorage,
    upload_folder: str,
) -> Generator[str, None, None]:
    """Temporarily store an uploaded PDF under a random UUID and guarantee deletion.

    Ensures uploaded resumes are never stored permanently or exposed publicly.
    """
    os.makedirs(upload_folder, exist_ok=True)
    temp_name = f"{uuid.uuid4().hex}.pdf"
    temp_path = os.path.join(upload_folder, temp_name)
    try:
        file_storage.save(temp_path)
        yield temp_path
    finally:
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except OSError:
            pass

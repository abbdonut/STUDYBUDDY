import re
import uuid
from pathlib import Path

from pypdf import PdfReader
from werkzeug.utils import secure_filename


MAX_STORED_TEXT_CHARS = 200_000


def allowed_file(filename):
    return bool(filename) and "." in filename and filename.rsplit(".", 1)[1].lower() == "pdf"


def save_upload(file_storage, upload_folder):
    original_name = secure_filename(file_storage.filename or "document.pdf")
    if not original_name or not allowed_file(original_name):
        raise ValueError("Only PDF files are allowed.")

    upload_dir = Path(upload_folder)
    upload_dir.mkdir(parents=True, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex}_{original_name}"
    destination = upload_dir / stored_name
    file_storage.save(destination)
    return original_name, stored_name, destination.stat().st_size, destination


def extract_text(pdf_path):
    try:
        reader = PdfReader(str(pdf_path))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise ValueError("This PDF is password-protected and cannot be read.") from exc

        parts = []
        total_chars = 0
        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                parts.append(text.strip())
                total_chars += len(text)
                if total_chars >= MAX_STORED_TEXT_CHARS:
                    break

        extracted = "\n\n".join(parts).strip()
        if not extracted:
            raise ValueError(
                "No readable text was found. This PDF may be scanned images or contain only pictures."
            )
        return extracted[:MAX_STORED_TEXT_CHARS]
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF could not be processed. Please check that it is a valid PDF.") from exc


def prepare_quiz_context(text, max_chars=16_000, chunk_chars=4_000):
    """Return a representative document excerpt, sampling chunks for long PDFs."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_chars:
        return text

    chunks = [text[i : i + chunk_chars] for i in range(0, len(text), chunk_chars)]
    if len(chunks) <= 4:
        selected = chunks
    else:
        indexes = [round(i * (len(chunks) - 1) / 3) for i in range(4)]
        selected = [chunks[index] for index in sorted(set(indexes))]

    return "\n\n".join(selected)[:max_chars]

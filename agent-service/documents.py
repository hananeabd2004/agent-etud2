"""Extraction de texte depuis les documents importés (PDF, DOCX, PPTX, TXT)."""

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from docx import Document
from pptx import Presentation

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt"}


def extract_text_from_file(filename: str, file_content: bytes) -> str:
    extension = Path(filename).suffix.lower()

    try:
        if extension == ".txt":
            return file_content.decode("utf-8-sig")

        if extension == ".pdf":
            reader = PdfReader(BytesIO(file_content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)

        if extension == ".docx":
            document = Document(BytesIO(file_content))
            return "\n".join(p.text for p in document.paragraphs)

        if extension == ".pptx":
            presentation = Presentation(BytesIO(file_content))
            parts = []
            for slide in presentation.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        parts.append(shape.text)
            return "\n".join(parts)

        raise ValueError("Format non pris en charge. Utilisez PDF, DOCX, PPTX ou TXT.")

    except ValueError:
        raise
    except Exception as error:
        raise ValueError(
            "Impossible de lire ce document. Vérifiez son format et son contenu."
        ) from error

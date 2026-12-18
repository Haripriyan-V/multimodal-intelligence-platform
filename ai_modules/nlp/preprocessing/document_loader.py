"""Text document extraction utilities (.txt, .md, .csv, .docx, .pdf)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Tuple

import pandas as pd

SUPPORTED_TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".docx", ".pdf"}


def extract_text_from_upload(filename: str, content: bytes) -> Tuple[str, str]:
    """Extract plain text from uploaded .txt, .md, .csv, or .docx bytes."""
    if not filename:
        raise ValueError("Uploaded text file must have a filename.")
    if not content:
        raise ValueError("Uploaded text file is empty.")

    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_TEXT_EXTENSIONS:
        raise ValueError(
            f"Unsupported text file extension '{suffix}'. Supported: {sorted(SUPPORTED_TEXT_EXTENSIONS)}"
        )

    if suffix in {".txt", ".md"}:
        for enc in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                text = content.decode(enc).strip()
                if not text:
                    raise ValueError("Uploaded text file contains no readable text.")
                return text, suffix
            except UnicodeDecodeError:
                continue
        raise ValueError("Unable to decode text file.")

    if suffix == ".csv":
        df = pd.read_csv(io.BytesIO(content))
        if df.empty:
            raise ValueError("Uploaded CSV contains no rows.")
        text_cols = [c for c in df.columns if df[c].dtype == object or str(df[c].dtype) == "str"]
        if text_cols:
            lines = df[text_cols].fillna("").astype(str).agg(" ".join, axis=1).tolist()
        else:
            lines = df.fillna("").astype(str).agg(" ".join, axis=1).tolist()
        joined = "\n".join(line.strip() for line in lines if line.strip())
        if not joined:
            raise ValueError("CSV file has no text content.")
        return joined, suffix

    if suffix == ".docx":
        try:
            from docx import Document

            doc = Document(io.BytesIO(content))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            text = "\n".join(paragraphs)
            if not text:
                raise ValueError("DOCX document contains no paragraph text.")
            return text, suffix
        except ImportError as exc:
            raise RuntimeError("python-docx is required to parse .docx files.") from exc

    # .pdf
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        text = "\n\n".join(p for p in pages if p)
        if not text:
            raise ValueError("PDF document contains no extractable text.")
        return text, suffix
    except ImportError as exc:
        raise RuntimeError("pypdf is required to parse .pdf files.") from exc

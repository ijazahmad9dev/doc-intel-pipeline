"""
Document Ingestion Module
Reads PDF and plain-text files from a folder and returns clean text content.
"""

import re
from pathlib import Path
from typing import Dict


class DocumentIngestion:
    """Loads and cleans text from PDF and TXT files."""

    SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".text"}

    def load_folder(self, folder: Path) -> Dict[str, str]:
        """
        Scan a folder for supported documents and return {filename: cleaned_text}.
        """
        documents: Dict[str, str] = {}
        files = sorted(
            f for f in folder.iterdir()
            if f.suffix.lower() in self.SUPPORTED_EXTENSIONS
        )
        if not files:
            return documents

        for filepath in files:
            try:
                text = self._read_file(filepath)
                if text.strip():
                    documents[filepath.name] = self._clean_text(text)
                else:
                    print(f"  [WARN] Empty content: {filepath.name}")
            except Exception as exc:
                print(f"  [WARN] Could not read {filepath.name}: {exc}")

        return documents

    def _read_file(self, filepath: Path) -> str:
        """Dispatch to the correct reader based on file extension."""
        ext = filepath.suffix.lower()
        if ext == ".pdf":
            return self._read_pdf(filepath)
        return self._read_text(filepath)

    def _read_pdf(self, filepath: Path) -> str:
        """
        Extract text from a PDF using pdfminer.six (preferred) with
        PyPDF2 as a fallback.
        """
        # Primary: pdfminer.six
        try:
            from pdfminer.high_level import extract_text as pdfminer_extract
            text = pdfminer_extract(str(filepath))
            if text and text.strip():
                return text
        except ImportError:
            pass
        except Exception as exc:
            print(f"    [pdfminer] {filepath.name}: {exc}")

        # Fallback: pypdf
        try:
            import pypdf
            reader = pypdf.PdfReader(str(filepath))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages)
        except ImportError:
            pass
        except Exception as exc:
            print(f"    [pypdf] {filepath.name}: {exc}")

        # Fallback: PyPDF2 (older API)
        try:
            import PyPDF2
            with open(filepath, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages)
        except ImportError:
            pass
        except Exception as exc:
            print(f"    [PyPDF2] {filepath.name}: {exc}")

        raise RuntimeError(f"No PDF reader available for {filepath.name}. "
                           "Install pdfminer.six: pip install pdfminer.six")

    @staticmethod
    def _read_text(filepath: Path) -> str:
        """Read a plain text file, trying common encodings."""
        for encoding in ("utf-8", "latin-1", "cp1252"):
            try:
                return filepath.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue
        return filepath.read_bytes().decode("utf-8", errors="replace")

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        Normalize whitespace and remove artefacts common in PDF extractions.
        """
        # Collapse multiple blank lines
        text = re.sub(r"\n{3,}", "\n\n", text)
        # Remove non-printable control characters (keep newline/tab)
        text = re.sub(r"[^\S\n\t]+", " ", text)
        # Strip leading/trailing whitespace per line
        lines = [line.strip() for line in text.splitlines()]
        text = "\n".join(lines)
        return text.strip()

import os
import sys
import types
from pathlib import Path
from typing import List, Dict, Any, Union

# ==============================
#  API KEYS & EMAIL CONFIG
# ==============================
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY', '')

EMAIL_CONFIG = {
    'sender_email': os.getenv('SENDER_EMAIL', 'mail.test.auropro@gmail.com'),
    'sender_name': os.getenv('SENDER_NAME', 'Test Mail'),
    'sender_passkey': os.getenv('SENDER_PASSKEY', 'yplk urnk mlhk wogg'),
}

# ==============================
#  UPLOAD CONFIG
# ==============================
UPLOAD_DIR = os.getenv('UPLOAD_DIR', '/tmp/uploads3')
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ==============================
#  MODEL CONFIG
# ==============================
GEMINI_MODEL_ID = "gemini-2.5-flash"

# ==============================
#  APP CONFIG
# ==============================
APP_TITLE = "ACORD 125 Document Processor"
APP_VERSION = "1.0.0"
HOST = "0.0.0.0"
PORT = 8080

# ==============================
#  CORS CONFIG
# ==============================
CORS_ORIGINS = ["*"]
CORS_METHODS = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
CORS_HEADERS = ["*"]

# ==============================
#  UNSTRUCTURED LIBRARY CHECK
# ==============================
try:
    from unstructured.partition.pdf import partition_pdf
    HAS_UNSTRUCTURED = True
except ImportError:
    HAS_UNSTRUCTURED = False

# ==============================
#  FALLBACK FOR unstructured.partition.pdf
# ==============================
if not HAS_UNSTRUCTURED:
    def _extract_text_with_pypdf2(file: Union[str, bytes, Path]) -> List[Dict[str, Any]]:
        """Try to extract text using PyPDF2 if available."""
        try:
            from PyPDF2 import PdfReader  # type: ignore
        except Exception:
            return []
        pages = []
        try:
            if isinstance(file, (bytes, bytearray)):
                from io import BytesIO
                reader = PdfReader(BytesIO(file))
            else:
                reader = PdfReader(str(file))
            for i, page in enumerate(reader.pages):
                try:
                    text = page.extract_text() or ""
                except Exception:
                    text = ""
                pages.append({"page_number": i + 1, "text": text})
        except Exception:
            return []
        return pages

    def partition_pdf(filename_or_bytes: Union[str, bytes, Path], **kwargs) -> List[Any]:
        """
        Minimal drop-in fallback for unstructured.partition.pdf.partition_pdf.
        Returns lightweight objects with .text attribute so existing code works.
        """
        class _Element:
            def __init__(self, text: str, page_number: int = 0):
                self.text = text
                self.page_number = page_number

            def __repr__(self):
                return f"<MockElement page={self.page_number} len={len(self.text)}>"

        pages = _extract_text_with_pypdf2(filename_or_bytes)
        if pages:
            return [_Element(p["text"] or "", p["page_number"]) for p in pages]

        # Fallback placeholder message
        try:
            if isinstance(filename_or_bytes, (str, Path)) and Path(filename_or_bytes).exists():
                return [
                    _Element(
                        f"[placeholder] Could not parse PDF at {str(filename_or_bytes)}. "
                        f"Install 'unstructured' or 'PyPDF2' for proper extraction.",
                        1,
                    )
                ]
        except Exception:
            pass

        return [
            _Element(
                "[placeholder] PDF parsing not available. Install 'unstructured' or 'PyPDF2' for extraction.",
                0,
            )
        ]

    unstructured_pkg = types.ModuleType("unstructured")
    partition_pkg = types.ModuleType("unstructured.partition")
    pdf_mod = types.ModuleType("unstructured.partition.pdf")

    pdf_mod.partition_pdf = partition_pdf
    partition_pkg.pdf = pdf_mod
    unstructured_pkg.partition = partition_pkg

    sys.modules["unstructured"] = unstructured_pkg
    sys.modules["unstructured.partition"] = partition_pkg
    sys.modules["unstructured.partition.pdf"] = pdf_mod

    HAS_UNSTRUCTURED = True  
    print("⚠️  Using fallback for 'unstructured.partition.pdf' (PyPDF2 or placeholder mode).")



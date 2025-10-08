# requirements/utils.py
import logging
import pdfplumber
from pathlib import Path

# Try optional Aspose imports (do not crash if they fail)
ASPOSE_AVAILABLE = True
try:
    import aspose.words as aw
    import aspose.slides as slides
except Exception as e:
    aw = None
    slides = None
    ASPOSE_AVAILABLE = False
    logging.warning("Aspose modules unavailable or failed to load: %s. DOCX/PPTX->PDF conversions will be disabled.", e)

# Import HAS_UNSTRUCTURED from config and try to import partition_pdf safely
try:
    from entrypoint.config import HAS_UNSTRUCTURED  # config shim should register the module
except Exception:
    # fallback if config path differs — attempt plain config import (depends on sys.path setup)
    try:
        from config import HAS_UNSTRUCTURED
    except Exception:
        HAS_UNSTRUCTURED = False

partition_pdf = None
if HAS_UNSTRUCTURED:
    try:
        # This import should work if your config.py shim registered the module
        from unstructured.partition.pdf import partition_pdf  # type: ignore
    except Exception as e:
        logging.warning("Failed to import partition_pdf from unstructured.partition.pdf: %s", e)
        partition_pdf = None

# Setup logging (idempotent)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

def convert_docx_to_pdf(input_path, output_path):
    """Convert DOCX to PDF using aspose-words (returns False when Aspose isn't available)"""
    if not ASPOSE_AVAILABLE or aw is None:
        logging.error("Aspose.Words not available. Skipping DOCX->PDF conversion for %s.", input_path)
        return False

    logging.info(f"Converting DOCX to PDF: {input_path} -> {output_path}")
    try:
        doc = aw.Document(input_path)
        doc.save(output_path, aw.SaveFormat.PDF)
        logging.info(f"Successfully converted DOCX to PDF: {output_path}")
        return True
    except Exception as e:
        logging.error(f"Error converting DOCX to PDF: {e}")
        return False

def convert_pptx_to_pdf(input_path, output_path):
    """Convert PPTX to PDF using aspose-slides (returns False when Aspose isn't available)"""
    if not ASPOSE_AVAILABLE or slides is None:
        logging.error("Aspose.Slides not available. Skipping PPTX->PDF conversion for %s.", input_path)
        return False

    logging.info(f"Converting PPTX to PDF: {input_path} -> {output_path}")
    try:
        # some aspose.slides versions expect Presentation to be used as context manager, others not
        pres = slides.Presentation(input_path)
        try:
            pres.save(output_path, slides.export.SaveFormat.PDF)
        finally:
            try:
                pres.close()
            except Exception:
                pass
        logging.info(f"Successfully converted PPTX to PDF: {output_path}")
        return True
    except Exception as e:
        logging.error(f"Error converting PPTX to PDF: {e}")
        return False

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF using pdfplumber"""
    texts = []
    try:
        logging.info(f"Opening PDF for extraction: {pdf_path}")
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                # safe call to extract_text
                try:
                    page_text = page.extract_text(x_tolerance=2, y_tolerance=2)
                except Exception:
                    page_text = None

                if page_text:
                    texts.append(page_text.strip())

                try:
                    tables = page.extract_tables()
                except Exception:
                    tables = []

                for table_num, table in enumerate(tables, start=1):
                    table_text = "\n".join(
                        ["\t".join(cell if cell else "" for cell in row) for row in table]
                    )
                    texts.append(f"\n[Table {table_num} on Page {page_num}]\n{table_text}\n")

        result = "\n\n".join(texts).strip()
        logging.info(f"Total extracted text length from PDF: {len(result)}")
        return result
    except Exception as e:
        logging.error(f"Error extracting PDF text: {e}")
        return ""

def extract_text_with_unstructured(pdf_path):
    """Fallback extraction using unstructured.partition.pdf (if available)"""
    if not HAS_UNSTRUCTURED or partition_pdf is None:
        logging.warning("unstructured.partition.pdf not available, skipping fallback extraction.")
        return ""
    try:
        logging.info(f"Attempting fallback extraction using unstructured for: {pdf_path}")
        elements = partition_pdf(filename_or_bytes=pdf_path)
        # Support both real unstructured Elements (with .text) and our shim objects
        texts = []
        for el in elements:
            # el may be dict-like or object with .text
            text = ""
            if hasattr(el, "text"):
                try:
                    text = el.text or ""
                except Exception:
                    text = ""
            elif isinstance(el, dict):
                text = el.get("text", "") or ""
            else:
                # fallback: str(el)
                text = str(el) or ""
            if text:
                texts.append(text)
        result = "\n\n".join(texts).strip()
        logging.info(f"Extracted text length using unstructured: {len(result)}")
        return result
    except Exception as e:
        logging.error(f"Error extracting PDF with unstructured: {e}")
        return ""

# The parsing helpers remain unchanged
def parse_acord_analysis_to_table(acord_analysis_text):
    if not acord_analysis_text or "NO ACORD 125 COMMERCIAL INSURANCE APPLICATION DATA IDENTIFIED" in acord_analysis_text:
        return []

    table_data = []
    lines = acord_analysis_text.strip().split('\n')

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if ':' not in line:
            continue
        try:
            parts = line.split('|')

            if len(parts) >= 3:
                field_value_part = parts[0].strip()
                source_part = parts[1].strip()
                confidence_part = parts[2].strip()

                if ':' in field_value_part:
                    field_name, value = field_value_part.split(':', 1)
                    field_name = field_name.strip()
                    value = value.strip()
                else:
                    continue

                source = ""
                if source_part.startswith('SOURCE:'):
                    source = source_part[7:].strip()

                confidence = "N/A"
                if confidence_part.startswith('CONFIDENCE:'):
                    conf_value = confidence_part[11:].strip()
                    if conf_value and conf_value not in ['', ' ']:
                        confidence = conf_value

            elif len(parts) == 2:
                field_value_part = parts[0].strip()
                second_part = parts[1].strip()

                if ':' in field_value_part:
                    field_name, value = field_value_part.split(':', 1)
                    field_name = field_name.strip()
                    value = value.strip()
                else:
                    continue

                if second_part.startswith('SOURCE:'):
                    source = second_part[7:].strip()
                    confidence = "N/A"
                elif second_part.startswith('CONFIDENCE:'):
                    source = ""
                    conf_value = second_part[11:].strip()
                    confidence = conf_value if conf_value else "N/A"
                else:
                    source = ""
                    confidence = "N/A"

            elif len(parts) == 1:
                field_value_part = parts[0].strip()
                if ':' in field_value_part:
                    field_name, value = field_value_part.split(':', 1)
                    field_name = field_name.strip()
                    value = value.strip()
                    source = ""
                    confidence = "N/A"
                else:
                    continue
            else:
                continue

            if not value or value.lower() in ['not found', 'n/a', '']:
                value = "NOT FOUND"

            if not source:
                source = ""

            if not confidence or confidence.lower() in ['', ' ', 'n/a']:
                confidence = "N/A"

            table_data.append({
                "field_name": field_name,
                "value": value,
                "source": source,
                "confidence": confidence
            })

        except Exception as e:
            logging.warning(f"Error parsing line: '{line}' - {e}")
            continue

    return table_data

def extract_missing_fields(acord_analysis_table):
    if not acord_analysis_table:
        return []

    missing_fields = []
    for item in acord_analysis_table:
        if item.get('value', '').upper() == 'NOT FOUND':
            missing_fields.append(item.get('field_name', ''))

    return [field for field in missing_fields if field]

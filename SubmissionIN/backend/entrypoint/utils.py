import logging
import pdfplumber
import aspose.words as aw
import aspose.slides as slides
from entrypoint.config import HAS_UNSTRUCTURED

if HAS_UNSTRUCTURED:
    from unstructured.partition.pdf import partition_pdf

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

def convert_docx_to_pdf(input_path, output_path):
    """Convert DOCX to PDF using aspose-words"""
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
    """Convert PPTX to PDF using aspose-slides"""
    logging.info(f"Converting PPTX to PDF: {input_path} -> {output_path}")
    try:
        with slides.Presentation(input_path) as presentation:
            presentation.save(output_path, slides.export.SaveFormat.PDF)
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
                page_text = page.extract_text(x_tolerance=2, y_tolerance=2)
                if page_text:
                    texts.append(page_text.strip())
               
                tables = page.extract_tables()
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
    """Fallback extraction using unstructured.partition.pdf"""
    if not HAS_UNSTRUCTURED:
        logging.warning("unstructured package not installed, skipping fallback extraction.")
        return ""
    try:
        logging.info(f"Attempting fallback extraction using unstructured for: {pdf_path}")
        elements = partition_pdf(filename=pdf_path)
        texts = [el.text for el in elements if hasattr(el, "text") and el.text]
        result = "\n\n".join(texts).strip()
        logging.info(f"Extracted text length using unstructured: {len(result)}")
        return result
    except Exception as e:
        logging.error(f"Error extracting PDF with unstructured: {e}")
        return ""

def parse_acord_analysis_to_table(acord_analysis_text):
    """Parse the ACORD analysis text into a structured table format with improved robustness"""
    if not acord_analysis_text or "NO ACORD 125 COMMERCIAL INSURANCE APPLICATION DATA IDENTIFIED" in acord_analysis_text:
        return []
   
    table_data = []
    lines = acord_analysis_text.strip().split('\n')
   
    for line in lines:
        line = line.strip()
        if not line:
            continue
           
        if not ':' in line:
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
    """Extract fields marked as 'NOT FOUND' from parsed ACORD analysis table"""
    if not acord_analysis_table:
        return []
   
    missing_fields = []
    for item in acord_analysis_table:
        if item.get('value', '').upper() == 'NOT FOUND':
            missing_fields.append(item.get('field_name', ''))
   
    return [field for field in missing_fields if field]
import os
import logging
import uuid
from pathlib import Path
from phi.agent import Agent, RunResponse
from phi.model.google import Gemini
from phi.tools.email import EmailTools
import extract_msg
from bs4 import BeautifulSoup

from config import GEMINI_MODEL_ID, EMAIL_CONFIG
from requirements.utils import (
    extract_text_from_pdf,
    extract_text_with_unstructured,
    convert_docx_to_pdf,
    convert_pptx_to_pdf,
)
from prompts import create_image_analysis_prompt

# Initialize Phi Agent
analysis_agent = Agent(
    model=Gemini(id=GEMINI_MODEL_ID),
    markdown=True,
)

def process_image_with_agent(image_path, filename):
    """Process image using Phi agent for text extraction"""
    if not os.path.exists(image_path):
        return "Image file not found"
   
    image_prompt = create_image_analysis_prompt(filename)
   
    try:
        run_response: RunResponse = analysis_agent.run(
            image_prompt,
            images=[image_path]
        )
        return run_response.content
    except Exception as e:
        logging.error(f"Error processing image {filename}: {e}")
        return "Image processing failed"

def process_msg_file(msg_path, session_dir):
    """Process .msg email file and extract email data and attachments"""
    logging.info(f"Processing MSG file: {msg_path}")
   
    try:
        msg = extract_msg.Message(msg_path)
        msg_sender = msg.sender
        msg_subject = msg.subject
        msg_date = msg.date
       
        raw_body = msg.body or msg.htmlBody or b"No content"
        if isinstance(raw_body, bytes):
            raw_body = raw_body.decode(errors="ignore")
       
        soup = BeautifulSoup(raw_body, "html.parser")
        clean_body = soup.get_text(separator="\n", strip=True)
       
        email_data = {
            "sender": msg_sender,
            "subject": msg_subject,
            "date": str(msg_date),
            "body": clean_body
        }
       
        logging.info(f"Email From: {msg_sender}")
        logging.info(f"Subject: {msg_subject}")
        logging.info(f"Date: {msg_date}")
       
        extracted_texts = {}
        filenames = []
       
        email_filename = f"Email_Body_{Path(msg_path).stem}.txt"
        filenames.append(email_filename)
        extracted_texts[email_filename] = f"Email Body:\nFrom: {msg_sender}\nSubject: {msg_subject}\nDate: {msg_date}\n\n{clean_body}"
       
        if msg.attachments:
            logging.info(f"Found {len(msg.attachments)} attachments")
            attachment_dir = os.path.join(session_dir, "attachments")
            os.makedirs(attachment_dir, exist_ok=True)
           
            for att in msg.attachments:
                try:
                    att_filename = att.longFilename or att.shortFilename
                    if not att_filename:
                        continue
                       
                    filenames.append(att_filename)
                   
                    save_result = att.save(customPath=attachment_dir)
                    saved_path = None
                   
                    if isinstance(save_result, tuple) and len(save_result) == 2:
                        saved_path = save_result[1]
                    else:
                        saved_path = os.path.join(attachment_dir, att_filename)
                   
                    logging.info(f"Saved attachment: {att_filename} at {saved_path}")
                   
                    file_ext = Path(saved_path).suffix.lower()
                    extracted_text = ""
                   
                    if file_ext == ".pdf":
                        extracted_text = extract_text_from_pdf(saved_path)
                        if not extracted_text:
                            extracted_text = extract_text_with_unstructured(saved_path)
                   
                    elif file_ext == ".docx":
                        pdf_path = saved_path.replace(".docx", ".pdf")
                        if convert_docx_to_pdf(saved_path, pdf_path):
                            extracted_text = extract_text_from_pdf(pdf_path)
                            if not extracted_text:
                                extracted_text = extract_text_with_unstructured(pdf_path)
                        else:
                            extracted_text = f"Failed to convert {att_filename} to PDF"
                   
                    elif file_ext == ".pptx":
                        pdf_path = saved_path.replace(".pptx", ".pdf")
                        if convert_pptx_to_pdf(saved_path, pdf_path):
                            extracted_text = extract_text_from_pdf(pdf_path)
                            if not extracted_text:
                                extracted_text = extract_text_with_unstructured(pdf_path)
                        else:
                            extracted_text = f"Failed to convert {att_filename} to PDF"
                   
                    elif file_ext in [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff"]:
                        extracted_text = process_image_with_agent(saved_path, att_filename)
                   
                    extracted_texts[att_filename] = extracted_text
                   
                    if extracted_text:
                        logging.info(f"Successfully extracted {len(extracted_text)} characters from {att_filename}")
                   
                except Exception as e:
                    logging.error(f"Error processing attachment {att_filename}: {e}")
                    extracted_texts[att_filename] = f"Error processing attachment: {str(e)}"
       
        return {
            "email_data": email_data,
            "extracted_texts": extracted_texts,
            "filenames": filenames
        }
       
    except Exception as e:
        logging.error(f"Error processing MSG file {msg_path}: {e}")
        return None

def process_msg_file_for_attachments(msg_path, session_dir):
    """Extract metadata and attachment details from .msg file without processing content"""
    logging.info(f"Extracting attachments from MSG file: {msg_path}")
   
    try:
        msg = extract_msg.Message(msg_path)
        msg_sender = msg.sender
        msg_subject = msg.subject
        msg_date = msg.date
       
        email_data = {
            "sender": msg_sender,
            "subject": msg_subject,
            "date": str(msg_date)
        }
       
        attachments = []
        if msg.attachments:
            logging.info(f"Found {len(msg.attachments)} attachments")
            attachment_dir = os.path.join(session_dir, "attachments")
            os.makedirs(attachment_dir, exist_ok=True)
           
            for att in msg.attachments:
                try:
                    att_filename = att.longFilename or att.shortFilename or f"attachment_{uuid.uuid4().hex}"
                    if not att_filename:
                        continue
                   
                    save_result = att.save(customPath=attachment_dir)
                    saved_path = None
                   
                    if isinstance(save_result, tuple) and len(save_result) == 2:
                        saved_path = save_result[1]
                    else:
                        saved_path = os.path.join(attachment_dir, att_filename)
                   
                    file_size = os.path.getsize(saved_path) / (1024 * 1024)
                   
                    attachments.append({
                        "filename": att_filename,
                        "size_mb": round(file_size, 2),
                        "temp_path": saved_path
                    })
                   
                    logging.info(f"Extracted attachment: {att_filename} ({file_size:.2f} MB)")
                   
                except Exception as e:
                    logging.error(f"Error extracting attachment {att_filename}: {e}")
                    attachments.append({
                        "filename": att_filename,
                        "size_mb": 0,
                        "temp_path": None,
                        "error": str(e)
                    })
       
        return {
            "email_data": email_data,
            "attachments": attachments
        }
       
    except Exception as e:
        logging.error(f"Error processing MSG file {msg_path}: {e}")
        return {
            "email_data": None,
            "attachments": [],
            "error": str(e)
        }

def send_missing_fields_email(recipient_email, missing_fields):
    """Send email with missing fields information"""
    try:
        email_agent = Agent(
            model=Gemini(id=GEMINI_MODEL_ID),
            tools=[
                EmailTools(
                    receiver_email=recipient_email,
                    sender_email=EMAIL_CONFIG['sender_email'],
                    sender_name=EMAIL_CONFIG['sender_name'],
                    sender_passkey=EMAIL_CONFIG['sender_passkey'],
                )
            ]
        )
       
        email_body = f"""Dear Recipient,
 
Thank you for submitting the ACORD 125 Commercial Insurance Application documents. Upon review, we found that some required fields are missing or incomplete. Please provide the following information:
 
Missing Fields:
{chr(10).join([f"- {field}" for field in missing_fields])}
 
Please reply with the missing details or submit updated documents.
 
Best regards,
{EMAIL_CONFIG['sender_name']}
"""
       
        email_prompt = f"""
Send an email to {recipient_email} with the following details:
- Subject: Request for Missing ACORD 125 Form Information
- Body: {email_body}
"""
       
        email_agent.run(email_prompt)
        logging.info(f"Email sent to {recipient_email}")
        return True
       
    except Exception as e:
        logging.error(f"Failed to send email: {e}")
        return False
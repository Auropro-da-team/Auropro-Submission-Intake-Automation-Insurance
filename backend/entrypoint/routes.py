import os
import shutil
import uuid
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from fastapi import File, UploadFile, HTTPException, Form, APIRouter
from fastapi.responses import JSONResponse
from phi.agent import RunResponse, Agent
from phi.model.google import Gemini 

from config import UPLOAD_DIR
from processor import (
    process_msg_file,
    process_msg_file_for_attachments,
    process_image_with_agent,
    send_missing_fields_email,
    analysis_agent
)
from requirements.utils import (
    extract_text_from_pdf,
    extract_text_with_unstructured,
    convert_docx_to_pdf,
    convert_pptx_to_pdf,
    parse_acord_analysis_to_table,
    extract_missing_fields,
)
from prompts import (
    create_intent_analysis_prompt,
    create_acord_analysis_prompt
)

router = APIRouter()

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@router.post("/list-msg-attachments/")
async def list_msg_attachments(files: List[UploadFile] = File(...)):
    """Endpoint to list attachments in .msg files"""
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")
   
    session_id = str(uuid.uuid4())
    session_dir = os.path.join(UPLOAD_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)
   
    try:
        results = []
       
        for file in files:
            if not file.filename:
                continue
           
            file_ext = Path(file.filename).suffix.lower()
            if file_ext != ".msg":
                results.append({
                    "filename": file.filename,
                    "is_msg": False,
                    "email_data": None,
                    "attachments": [],
                    "error": "Not an MSG file"
                })
                continue
           
            file_path = os.path.join(session_dir, file.filename)
           
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
           
            msg_result = process_msg_file_for_attachments(file_path, session_dir)
           
            results.append({
                "filename": file.filename,
                "is_msg": True,
                "email_data": msg_result["email_data"],
                "attachments": msg_result["attachments"],
                "error": msg_result.get("error", None)
            })
       
        response_data = {
            "success": True,
            "session_id": session_id,
            "results": results
        }
       
        return JSONResponse(response_data)
   
    except Exception as e:
        shutil.rmtree(session_dir, ignore_errors=True)
        logging.error(f"Error listing MSG attachments: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing MSG attachments: {str(e)}")
   
    finally:
        shutil.rmtree(session_dir, ignore_errors=True)

@router.post("/process-documents/")
async def process_documents(
    files: List[UploadFile] = File(...),
    recipient_email: Optional[str] = Form(None),
    attachment_paths: Optional[str] = Form(None)
):
    """Main endpoint to process uploaded documents (including .msg files and their attachments)"""
   
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")
   
    selected_attachment_paths = {}
    if attachment_paths:
        try:
            selected_attachment_paths = json.loads(attachment_paths)
        except json.JSONDecodeError:
            logging.error("Invalid attachment_paths JSON")
            raise HTTPException(status_code=400, detail="Invalid attachment_paths format")
   
    session_id = str(uuid.uuid4())
    session_dir = os.path.join(UPLOAD_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)
   
    try:
        extracted_texts = {}
        filenames = []
        email_data = None
       
        for file in files:
            if not file.filename:
                continue
           
            file_path = os.path.join(session_dir, file.filename)
           
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
           
            file_ext = Path(file.filename).suffix.lower()
           
            try:
                if file_ext == ".msg":
                    logging.info(f"Processing MSG file: {file.filename}")
                    msg_result = process_msg_file(file_path, session_dir)
                   
                    if msg_result:
                        email_data = msg_result["email_data"]
                        extracted_texts.update(msg_result["extracted_texts"])
                        for fname in msg_result["filenames"]:
                            if fname.startswith("Email_Body_") or fname in selected_attachment_paths:
                                filenames.append(fname)
                        logging.info(f"Successfully processed MSG file with {len(msg_result['filenames'])} items")
                    else:
                        logging.error(f"Failed to process MSG file: {file.filename}")
                        filenames.append(file.filename)
                        extracted_texts[file.filename] = f"Failed to process MSG file: {file.filename}"
               
                elif file_ext == ".pdf":
                    filenames.append(file.filename)
                    extracted_text = extract_text_from_pdf(file_path)
                    extracted_texts[file.filename] = extracted_text
               
                elif file_ext == ".docx":
                    filenames.append(file.filename)
                    pdf_path = file_path.replace(".docx", ".pdf")
                    if convert_docx_to_pdf(file_path, pdf_path):
                        extracted_text = extract_text_from_pdf(pdf_path)
                    else:
                        extracted_text = f"Failed to convert {file.filename} to PDF"
                    extracted_texts[file.filename] = extracted_text
               
                elif file_ext == ".pptx":
                    filenames.append(file.filename)
                    pdf_path = file_path.replace(".pptx", ".pdf")
                    if convert_pptx_to_pdf(file_path, pdf_path):
                        extracted_text = extract_text_from_pdf(pdf_path)
                    else:
                        extracted_text = f"Failed to convert {file.filename} to PDF"
                    extracted_texts[file.filename] = extracted_text
               
                elif file_ext in [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff"]:
                    filenames.append(file.filename)
                    extracted_text = process_image_with_agent(file_path, file.filename)
                    extracted_texts[file.filename] = extracted_text
               
            except Exception as e:
                logging.error(f"Error processing {file.filename}: {e}")
                if file.filename not in filenames:
                    filenames.append(file.filename)
                extracted_texts[file.filename] = f"Error processing file: {str(e)}"
       
        for att_filename, att_path in selected_attachment_paths.items():
            if att_filename not in filenames and os.path.exists(att_path):
                try:
                    file_ext = Path(att_filename).suffix.lower()
                   
                    if file_ext == ".pdf":
                        extracted_text = extract_text_from_pdf(att_path)
                        extracted_texts[att_filename] = extracted_text
                        filenames.append(att_filename)
                   
                    elif file_ext == ".docx":
                        pdf_path = os.path.join(session_dir, f"{Path(att_filename).stem}.pdf")
                        if convert_docx_to_pdf(att_path, pdf_path):
                            extracted_text = extract_text_from_pdf(pdf_path)
                            extracted_texts[att_filename] = extracted_text
                            filenames.append(att_filename)
                        else:
                            extracted_texts[att_filename] = f"Failed to convert {att_filename} to PDF"
                            filenames.append(att_filename)
                   
                    elif file_ext == ".pptx":
                        pdf_path = os.path.join(session_dir, f"{Path(att_filename).stem}.pdf")
                        if convert_pptx_to_pdf(att_path, pdf_path):
                            extracted_text = extract_text_from_pdf(pdf_path)
                            extracted_texts[att_filename] = extracted_text
                            filenames.append(att_filename)
                        else:
                            extracted_texts[att_filename] = f"Failed to convert {att_filename} to PDF"
                            filenames.append(att_filename)
                   
                    elif file_ext in [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff"]:
                        extracted_text = process_image_with_agent(att_path, att_filename)
                        extracted_texts[att_filename] = extracted_text
                        filenames.append(att_filename)
                   
                except Exception as e:
                    logging.error(f"Error processing attachment {att_filename}: {e}")
                    extracted_texts[att_filename] = f"Error processing attachment: {str(e)}"
                    filenames.append(att_filename)
       
        combined_texts = "\n\n".join([
            f"--- DOCUMENT: {filename} ---\n{text}\n--- END OF {filename} ---"
            for filename, text in extracted_texts.items() if text
        ])
       
        intent_prompt = create_intent_analysis_prompt(combined_texts, filenames, email_data)
        intent_response: RunResponse = analysis_agent.run(intent_prompt)
        intent_analysis = intent_response.content
       
        acord_prompt = create_acord_analysis_prompt(combined_texts, filenames, intent_analysis, email_data)
        acord_response: RunResponse = analysis_agent.run(acord_prompt)
        acord_analysis_text = acord_response.content
       
        acord_analysis_table = parse_acord_analysis_to_table(acord_analysis_text)
       
        missing_fields = extract_missing_fields(acord_analysis_table)
       
        if not recipient_email and email_data and email_data.get('sender'):
            recipient_email = email_data['sender']
           
        email_sent = False
        if recipient_email and missing_fields:
            email_sent = send_missing_fields_email(recipient_email, missing_fields)
       
        shutil.rmtree(session_dir, ignore_errors=True)
 
        print("session_id:", session_id, "| type:", type(session_id))
        print("processed_files:", filenames, "| type:", type(filenames))
        print("intent_analysis:", intent_analysis, "| type:", type(intent_analysis))
        print("acord_analysis_table:", acord_analysis_table, "| type:", type(acord_analysis_table))
        print("missing_fields:", missing_fields, "| type:", type(missing_fields))
        print("email_sent:", email_sent, "| type:", type(email_sent))
        print("recipient_email:", recipient_email, "| type:", type(recipient_email))
        print("processing_timestamp:", datetime.now().isoformat(), "| type:", type(datetime.now().isoformat()))
 
        response_data = {
            "success": True,
            "session_id": session_id,
            "processed_files": filenames,
            "intent_analysis": intent_analysis,
            "acord_analysis": acord_analysis_table,
            "missing_fields": missing_fields,
            "email_sent": email_sent,
            "recipient_email": recipient_email,
            "processing_timestamp": datetime.now().isoformat()
        }
       
        if email_data:
            response_data["email_context"] = email_data
           
        return JSONResponse(response_data)
       
    except Exception as e:
        shutil.rmtree(session_dir, ignore_errors=True)
        logging.error(f"Error processing documents: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing documents: {str(e)}")
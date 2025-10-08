def create_intent_analysis_prompt(document_texts, filenames, email_data=None):
    """Create prompt for document intent analysis"""
   
    email_context = ""
    if email_data:
        email_context = f"""
**EMAIL CONTEXT:**
- From: {email_data.get('sender', 'N/A')}
- Subject: {email_data.get('subject', 'N/A')}
- Date: {email_data.get('date', 'N/A')}
 
"""
   
    prompt = f"""
{email_context}Analyze these uploaded documents to determine what type of insurance activity they relate to.
 
**UPLOADED DOCUMENTS:**
{chr(10).join([f"- {filename}" for filename in filenames])}
 
**DOCUMENT CONTENTS:**
{document_texts}
 
**What are these documents about?**
Simply identify:
1. **Primary Purpose:** (New application, Policy renewal, Claim, Information request, Other)
2. **Insurance Type:** (Commercial, Auto, Property, Liability, Workers Comp, Other, or Unable to determine)
 
Keep your response brief and focused.
 
If not insurance-related, state: "NON-INSURANCE RELATED DOCUMENTS"
"""
    return prompt

def create_acord_analysis_prompt(document_texts, filenames, intent_analysis, email_data=None):
    """Create comprehensive prompt for ACORD 125 field extraction"""
   
    email_context = ""
    if email_data:
        email_context = f"""
**EMAIL CONTEXT:**
- From: {email_data.get('sender', 'N/A')}
- Subject: {email_data.get('subject', 'N/A')}
- Date: {email_data.get('date', 'N/A')}
 
"""
   
    prompt = f"""
You are an expert insurance data analyst specializing in ACORD 125 Commercial Insurance Application forms.
 
**DOCUMENT INTENT ANALYSIS:**
{intent_analysis}
 
{email_context}Based on the intent analysis above, I will provide you with extracted text from uploaded documents that may contain ACORD 125 form data or related insurance information.
 
**UPLOADED DOCUMENTS:**
{chr(10).join([f"- {filename}" for filename in filenames])}
 
**DOCUMENT CONTENTS:**
{document_texts}
 
Your task is to analyze ALL the provided text and extract any information that corresponds to ACORD 125 Commercial Insurance Application required fields.
 
**CRITICAL OUTPUT FORMATTING REQUIREMENTS:**
1. You MUST follow this EXACT format for each field:
   FIELD_NAME: VALUE | SOURCE: DOCUMENT_NAME | CONFIDENCE: LEVEL
2. Each field must be on its own line
3. Use exactly one pipe (|) to separate each section
4. If a field is not found, use: FIELD_NAME: NOT FOUND | SOURCE: | CONFIDENCE:
   (Note: Leave SOURCE empty but keep the pipe separators)
5. For CONFIDENCE, use only: High, Medium, Low, or leave empty if uncertain
6. Do NOT include additional explanatory text within the confidence field
7. Do NOT add extra information after the confidence level
 
**REQUIRED ACORD 125 FIELDS TO EXTRACT:**
 
FIRST NAMED INSURED NAME: [Extract value or "NOT FOUND"]
MAILING ADDRESS (INCLUDING ZIP+4): [Extract value or "NOT FOUND"]
BUSINESS PHONE NUMBER: [Extract value or "NOT FOUND"]
FEIN OR SOCIAL SECURITY NUMBER: [Extract value or "NOT FOUND"]
NAICS CODE: [Extract value or "NOT FOUND"]
BUSINESS ENTITY TYPE: [Extract value or "NOT FOUND"]
DATE BUSINESS STARTED: [Extract value or "NOT FOUND"]
DESCRIPTION OF PRIMARY OPERATIONS: [Extract value or "NOT FOUND"]
NATURE OF BUSINESS CATEGORY: [Extract value or "NOT FOUND"]
AGENCY NAME: [Extract value or "NOT FOUND"]
AGENCY CONTACT INFORMATION: [Extract value or "NOT FOUND"]
PRODUCER'S NAME: [Extract value or "NOT FOUND"]
PRODUCER'S LICENSE NUMBER: [Extract value or "NOT FOUND"]
NATIONAL PRODUCER NUMBER: [Extract value or "NOT FOUND"]
PROPOSED EFFECTIVE DATE: [Extract value or "NOT FOUND"]
PROPOSED EXPIRATION DATE: [Extract value or "NOT FOUND"]
LINES OF BUSINESS REQUESTED: [Extract value or "NOT FOUND"]
PREMIUM AMOUNTS BY COVERAGE LINE: [Extract value or "NOT FOUND"]
PAYMENT METHOD: [Extract value or "NOT FOUND"]
BILLING PLAN: [Extract value or "NOT FOUND"]
STREET ADDRESS, CITY, STATE, COUNTY, ZIP: [Extract value or "NOT FOUND"]
BUILDING AND LOCATION NUMBERS: [Extract value or "NOT FOUND"]
DESCRIPTION OF OPERATIONS AT EACH LOCATION: [Extract value or "NOT FOUND"]
NUMBER OF FULL-TIME EMPLOYEES: [Extract value or "NOT FOUND"]
NUMBER OF PART-TIME EMPLOYEES: [Extract value or "NOT FOUND"]
TOTAL BUILDING AREA: [Extract value or "NOT FOUND"]
OCCUPIED AREA: [Extract value or "NOT FOUND"]
ANNUAL REVENUES: [Extract value or "NOT FOUND"]
OWNER/TENANT STATUS: [Extract value or "NOT FOUND"]
SUBSIDIARY/PARENT COMPANY RELATIONSHIPS: [Extract value or "NOT FOUND"]
SAFETY PROGRAM INFORMATION: [Extract value or "NOT FOUND"]
PRIOR INSURANCE HISTORY: [Extract value or "NOT FOUND"]
ANY DECLINED, CANCELLED, OR NON-RENEWED POLICIES: [Extract value or "NOT FOUND"]
CLAIMS OR LOSSES (DATE, AMOUNT, STATUS): [Extract value or "NOT FOUND"]
OPEN/CLOSED CLAIM STATUS: [Extract value or "NOT FOUND"]
APPLICANT SIGNATURE DATE: [Extract value or "NOT FOUND"]
PRODUCER SIGNATURE DATE: [Extract value or "NOT FOUND"]
 
**EXAMPLE OUTPUT FORMAT:**
FIRST NAMED INSURED NAME: TechVision Corp | SOURCE: Business Operations Certificate - ACORD Compliant.pdf | CONFIDENCE: High
MAILING ADDRESS (INCLUDING ZIP+4): NOT FOUND | SOURCE: | CONFIDENCE:
DATE BUSINESS STARTED: NOT FOUND | SOURCE: | CONFIDENCE:
 
Remember: Extract ONLY information that is explicitly present. Do NOT make assumptions or add explanatory text.
"""
   
    return prompt

def create_image_analysis_prompt(filename):
    """Create prompt for image analysis"""
    return f"""
You are an insurance document analyst.
This is an image file named '{filename}' that may contain insurance forms or supporting documents.
Please extract all visible text and relevant structured data (form fields, names, dates, policy numbers, addresses, etc.) from the image.
If the image is unreadable or doesn't contain text, say: "NO RELEVANT TEXT FOUND".
"""
import os
from pathlib import Path

# API Keys
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY', '')

# Email Configuration
EMAIL_CONFIG = {
    'sender_email': os.getenv('SENDER_EMAIL', 'mail.test.auropro@gmail.com'),
    'sender_name': os.getenv('SENDER_NAME', 'Test Mail'),
    'sender_passkey': os.getenv('SENDER_PASSKEY', ''),
}

# Upload Configuration
UPLOAD_DIR = os.getenv('UPLOAD_DIR', '/tmp/uploads3')
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Model Configuration
GEMINI_MODEL_ID = "gemini-2.5-flash"

# Application Settings
APP_TITLE = "ACORD 125 Document Processor"
APP_VERSION = "1.0.0"
HOST = "0.0.0.0"
PORT = 8080

# CORS Settings
CORS_ORIGINS = ["*"]
CORS_METHODS = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
CORS_HEADERS = ["*"]

# Check for unstructured library
try:
    from unstructured.partition.pdf import partition_pdf
    HAS_UNSTRUCTURED = True
except ImportError:
    HAS_UNSTRUCTURED = False
# ACORD 125 Document Processor

A FastAPI-based document processing system that extracts and analyzes ACORD 125 Commercial Insurance Application forms from various document formats including PDF, DOCX, PPTX, images, and email (.msg) files.

## Features

- **Multi-format Support**: Process PDF, DOCX, PPTX, images (PNG, JPG, JPEG, GIF, BMP, TIFF), and MSG email files
- **Email Integration**: Extract attachments from .msg files and process them automatically
- **AI-Powered Analysis**: Uses Google Gemini AI to extract structured data from documents
- **ACORD 125 Field Extraction**: Automatically identifies and extracts all required ACORD 125 form fields
- **Missing Field Detection**: Identifies missing required fields
- **Automated Email Notifications**: Sends emails requesting missing information
- **Intent Analysis**: Determines document purpose and insurance type

## Project Structure

```
acord-document-processor/
├── main.py              # FastAPI app initialization & entry point
├── config.py            # Configuration settings
├── routes.py            # All API endpoints
├── processor.py         # Document processing logic
├── prompts.py           # Prompt templates for AI analysis
├── utils.py             # Utility functions
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables (create from .env.example)
├── .env.example         # Example environment file
└── README.md           # This file
```

## Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd acord-document-processor
```

2. **Create a virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your actual credentials
```

## Configuration

Edit the `.env` file with your credentials:

- `GOOGLE_API_KEY`: Your Google Gemini API key
- `SENDER_EMAIL`: Email address for sending notifications
- `SENDER_NAME`: Name to display in sent emails
- `SENDER_PASSKEY`: App password for email authentication
- `UPLOAD_DIR`: Directory for temporary file storage (default: `/tmp/uploads3`)

## Usage

### Start the Server

```bash
python main.py
```

The server will start on `http://0.0.0.0:8080`

### API Endpoints

#### 1. Health Check
```
GET /health
```
Returns server status and timestamp.

#### 2. List MSG Attachments
```
POST /list-msg-attachments/
```
Lists all attachments in uploaded .msg email files without processing them.

**Form Data:**
- `files`: List of .msg files

**Response:**
```json
{
  "success": true,
  "session_id": "uuid",
  "results": [
    {
      "filename": "email.msg",
      "is_msg": true,
      "email_data": {
        "sender": "sender@example.com",
        "subject": "Insurance Application",
        "date": "2025-01-15"
      },
      "attachments": [
        {
          "filename": "document.pdf",
          "size_mb": 2.5,
          "temp_path": "/path/to/file"
        }
      ]
    }
  ]
}
```

#### 3. Process Documents
```
POST /process-documents/
```
Process uploaded documents and extract ACORD 125 form data.

**Form Data:**
- `files`: List of files to process (PDF, DOCX, PPTX, images, or .msg)
- `recipient_email` (optional): Email address for missing field notifications
- `attachment_paths` (optional): JSON string mapping attachment filenames to paths

**Response:**
```json
{
  "success": true,
  "session_id": "uuid",
  "processed_files": ["file1.pdf", "file2.docx"],
  "intent_analysis": "Document intent analysis text",
  "acord_analysis": [
    {
      "field_name": "FIRST NAMED INSURED NAME",
      "value": "TechVision Corp",
      "source": "application.pdf",
      "confidence": "High"
    }
  ],
  "missing_fields": ["NAICS CODE", "DATE BUSINESS STARTED"],
  "email_sent": true,
  "recipient_email": "client@example.com",
  "processing_timestamp": "2025-10-07T10:30:00"
}
```

## Document Processing Flow

1. **Upload**: Documents are uploaded via multipart form data
2. **Conversion**: Non-PDF documents are converted to PDF
3. **Text Extraction**: Text is extracted from all documents
4. **Intent Analysis**: AI determines document purpose and insurance type
5. **ACORD Field Extraction**: AI extracts all ACORD 125 required fields
6. **Missing Field Detection**: System identifies fields marked as "NOT FOUND"
7. **Email Notification**: Optional automated email sent for missing information

## Supported ACORD 125 Fields

The system extracts 37 required ACORD 125 fields including:

- First Named Insured Name
- Mailing Address
- Business Phone Number
- FEIN/SSN
- NAICS Code
- Business Entity Type
- Date Business Started
- Description of Primary Operations
- Agency Information
- Producer Information
- Coverage Details
- Location Information
- Employee Counts
- Financial Information
- Claims History
- And more...

## Technologies Used

- **FastAPI**: Web framework
- **Google Gemini**: AI model for document analysis
- **pdfplumber**: PDF text extraction
- **Aspose.Words**: DOCX to PDF conversion
- **Aspose.Slides**: PPTX to PDF conversion
- **extract-msg**: MSG email file processing
- **BeautifulSoup**: HTML parsing
- **PhiData**: Agent framework for AI interactions

## Error Handling

The application includes comprehensive error handling:

- File processing errors are logged and returned in the response
- Session directories are automatically cleaned up
- Failed conversions are reported with descriptive messages
- Email sending failures are logged without stopping processing

## Logging

All operations are logged with timestamps and severity levels. Logs include:

- File processing status
- Text extraction results
- Conversion operations
- Error details
- Email sending status

## Security Notes

- Store sensitive credentials in `.env` file (not in version control)
- Use app-specific passwords for email authentication
- Temporary files are automatically cleaned up after processing
- API keys should be rotated regularly

## Development

To modify the application:

- **Add new endpoints**: Edit `routes.py`
- **Change AI prompts**: Edit `prompts.py`
- **Add utility functions**: Edit `utils.py`
- **Modify configuration**: Edit `config.py`
- **Change processing logic**: Edit `processor.py`

## Troubleshooting

### Common Issues

1. **PDF extraction fails**: Install `unstructured` package for fallback extraction
2. **Email not sending**: Verify SMTP credentials and app password
3. **Conversion errors**: Ensure Aspose licenses are valid
4. **Memory issues**: Reduce concurrent file processing or increase server memory

## License

[Specify your license here]

## Support

For issues and questions, please [create an issue](link-to-issues) or contact [support email].

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Changelog

### Version 1.0.0
- Initial release
- Support for multiple document formats
- ACORD 125 field extraction
- Email integration
- Automated missing field notifications

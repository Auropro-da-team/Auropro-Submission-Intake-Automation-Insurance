import { useState, useEffect } from 'react';
import { Upload, FileText, File, CheckCircle, AlertCircle, Paperclip, X, Image as ImageIcon, File as FileIcon } from 'lucide-react';

// Helper function to format file size
export const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`;
};

// Helper function to determine if a file is an image
export const isImageFile = (fileName) => {
  const imageExtensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff'];
  return imageExtensions.includes(fileName.toLowerCase().split('.').pop());
};

export default function FileUploader({ onProcess, error, setError, isProcessing, primaryFiles, setPrimaryFiles, supportingFiles, setSupportingFiles, processFilesRef, accept, maxFiles, recipientEmail, onCanContinue, selectedAttachments, setSelectedAttachments }) {
  const [dragOver, setDragOver] = useState(false);
  const [canContinue, setCanContinue] = useState(false);
  const [attachments, setAttachments] = useState([]);
  const maxFileSize = 10 * 1024 * 1024; // 10MB limit
  const validPrimaryExtensions = ['msg', 'pdf', 'docx', 'ppt', 'pptx'];

  // Fetch attachments when primaryFiles include an MSG file
  useEffect(() => {
    const fetchAttachments = async () => {
      const msgFiles = primaryFiles.filter(file => file.name.toLowerCase().endsWith('.msg'));
      if (msgFiles.length === 0) {
        setAttachments([]);
        setSelectedAttachments({});
        return;
      }

      try {
        const formData = new FormData();
        msgFiles.forEach(file => formData.append('files', file));
        const response = await fetch(`${import.meta.env.VITE_API_URL}/list-msg-attachments/`, {
          method: 'POST',
          body: formData,
          headers: {
            'Accept': 'application/json',
          },
          mode: 'cors',
          credentials: 'omit',
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${await response.text()}`);
        }

        const data = await response.json();
        console.log('Attachments response:', data);

        if (data.success) {
          const allAttachments = data.results?.filter(r => r.is_msg && r.attachments)?.flatMap(r => r.attachments) || [];
          setAttachments(allAttachments);
          const initialSelected = {};
          allAttachments.forEach(att => {
            if (att.temp_path) {
              initialSelected[att.filename] = att.temp_path;
            }
          });
          setSelectedAttachments(initialSelected);
        } else {
          setError('Failed to fetch attachments from MSG file(s): ' + (data.detail || 'Unknown error'));
          setAttachments([]);
          setSelectedAttachments({});
        }
      } catch (err) {
        console.error('Error fetching attachments:', err);
        setError(`Failed to fetch attachments: ${err.message}`);
        setAttachments([]);
        setSelectedAttachments({});
      }
    };

    fetchAttachments();
  }, [primaryFiles, setError, setSelectedAttachments]);

  // Update canContinue based on primaryFiles
  useEffect(() => {
    const arePrimaryFilesValid = primaryFiles.length > 0 && primaryFiles.every(file => {
      const ext = file.name.toLowerCase().split('.').pop();
      return validPrimaryExtensions.includes(ext) && file.size <= maxFileSize;
    });
    setCanContinue(arePrimaryFilesValid && !isProcessing && !error);
    if (onCanContinue) {
      onCanContinue(arePrimaryFilesValid && !isProcessing && !error);
    }
    console.log('Can continue updated:', arePrimaryFilesValid && !isProcessing && !error, {
      primaryFilesCount: primaryFiles.length,
      arePrimaryFilesValid,
      isProcessing,
      error
    });
  }, [primaryFiles, isProcessing, error, onCanContinue]);

  const handlePrimaryFileChange = (e) => {
    const rawFiles = Array.from(e.target.files);
    console.log('Raw primary files from input:', rawFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })));
    const newFiles = rawFiles.filter(file => {
      const ext = file.name.toLowerCase().split('.').pop();
      return validPrimaryExtensions.includes(ext) && file.size <= maxFileSize;
    });

    if (newFiles.length !== rawFiles.length) {
      setError('Some files were rejected: Invalid format (only MSG, PDF, DOCX, PPT allowed) or size exceeds 10MB.');
    }
    if (newFiles.length > 0) {
      setPrimaryFiles(newFiles);
      setError(null);
      console.log('Primary files uploaded:', newFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })));
    } else {
      setError('Please upload valid files (MSG, PDF, DOCX, PPT).');
      setPrimaryFiles([]);
      setAttachments([]);
      setSelectedAttachments({});
      console.log('Invalid primary files uploaded');
    }
  };

  const handleSupportingFilesChange = (e) => {
    const rawFiles = Array.from(e.target.files);
    console.log('Raw supporting files from input:', rawFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })));
    const newFiles = rawFiles.filter((file) => {
      const ext = file.name.toLowerCase().split('.').pop();
      return ['pdf', 'ppt', 'pptx', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'msg'].includes(ext) && file.size <= maxFileSize;
    });
    console.log('Filtered new supporting files:', newFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })));
    if (newFiles.length !== rawFiles.length) {
      setError('Some files were rejected: Invalid format or size exceeds 10MB.');
    }
    if (newFiles.length > 0) {
      if (newFiles.length + supportingFiles.length > maxFiles) {
        setError(`You can upload a maximum of ${maxFiles} supporting files.`);
        console.log('Too many files, exceeding maxFiles:', maxFiles);
      } else {
        setSupportingFiles((prevFiles) => [...prevFiles, ...newFiles]);
        setError(null);
        console.log('Supporting files uploaded:', [...supportingFiles, ...newFiles].map(file => ({ name: file.name, size: formatFileSize(file.size) })));
      }
    } else if (rawFiles.length > 0) {
      setError('Please upload valid files (PDF, PPT, DOCX, JPG, PNG, GIF, BMP, TIFF, or MSG).');
      console.log('Invalid supporting files uploaded');
    }
  };

  const handleRemovePrimaryFile = (index) => {
    setPrimaryFiles((prev) => {
      const updatedFiles = prev.filter((_, i) => i !== index);
      console.log('Primary file removed at index', index, 'New files:', updatedFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })));
      return updatedFiles;
    });
    setError(null);
    if (primaryFiles[index].name.toLowerCase().endsWith('.msg')) {
      setAttachments([]);
      setSelectedAttachments({});
    }
  };

  const handleRemoveSupportingFile = (index) => {
    setSupportingFiles((prev) => {
      const updatedFiles = prev.filter((_, i) => i !== index);
      console.log('Supporting file removed at index', index, 'New files:', updatedFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })));
      return updatedFiles;
    });
    setError(null);
  };

  const handleToggleAttachment = (filename, tempPath) => {
    setSelectedAttachments((prev) => {
      const newSelected = { ...prev };
      if (newSelected[filename]) {
        delete newSelected[filename];
      } else {
        newSelected[filename] = tempPath;
      }
      console.log('Selected attachments updated:', newSelected);
      return newSelected;
    });
  };

  const handleProcessFiles = async () => {
    if (primaryFiles.length === 0) {
      setError('Please upload at least one valid file (MSG, PDF, DOCX, PPT) to proceed.');
      console.log('Process files failed: No primary files uploaded');
      setCanContinue(false);
      return false;
    }

    const formData = new FormData();
    primaryFiles.forEach(file => formData.append('files', file));
    supportingFiles.forEach(file => formData.append('files', file));
    if (recipientEmail) {
      formData.append('recipient_email', recipientEmail);
    }
    if (Object.keys(selectedAttachments).length > 0) {
      formData.append('selected_attachments', JSON.stringify(selectedAttachments));
    }

    const maxRetries = 2;
    let attempt = 0;

    while (attempt <= maxRetries) {
      try {
        console.log('Processing files (attempt', attempt + 1, '):', {
          primaryFiles: primaryFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })),
          supportingFiles: supportingFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })),
          selectedAttachments,
          recipientEmail: recipientEmail || 'None'
        });

        const response = await fetch(`${import.meta.env.VITE_API_URL}/process-documents/`, {
          method: 'POST',
          body: formData,
          headers: {
            'Accept': 'application/json',
          },
          mode: 'cors',
          credentials: 'omit',
        });

        const textResponse = await response.text();
        console.log('Raw backend response:', textResponse);

        let data;
        try {
          data = JSON.parse(textResponse);
        } catch (e) {
          throw new Error('Invalid JSON response from server');
        }

        if (!response.ok) {
          throw new Error(data.detail || `HTTP ${response.status}: ${response.statusText}`);
        }

        // Validate response structure
        if (!data.acord_analysis || !Array.isArray(data.acord_analysis)) {
          throw new Error('Invalid response: acord_analysis is missing or not an array');
        }

        const result = {
          email_data: {
            sender: data.email_context?.sender || data.recipient_email || 'N/A',
            subject: data.email_context?.subject || 'ACORD 125 Application',
            date: data.processing_timestamp || new Date().toISOString(),
            body: data.email_context?.body || 'Processed by ACORD 125 Document Processor',
          },
          intent_analysis: data.intent_analysis || 'N/A',
          parsed_data: {
            extracted_fields: Object.fromEntries(
              data.acord_analysis.map(field => [
                field.field_name,
                {
                  value: field.value,
                  source: field.source,
                  confidence: field.confidence,
                  is_missing: field.value === 'NOT FOUND',
                },
              ])
            ),
            missing_fields: data.missing_fields || [],
            additional_observations: data.processed_files?.length > 0 ? 'Processed successfully' : 'No relevant data found',
            recommendations: data.missing_fields?.length > 0
              ? 'Request missing fields from the applicant.'
              : 'All fields complete, ready for review.',
          },
          structured_report: data.acord_analysis.length > 0
            ? data.acord_analysis.map(item =>
                `${item.field_name}: ${item.value || 'N/A'} | SOURCE: ${item.source || 'N/A'} | CONFIDENCE: ${item.confidence || 'N/A'}`
              ).join('\n')
            : 'No analysis available',
        };

        console.log('Processed result:', result);
        onProcess(result);
        setCanContinue(false);
        return true;
      } catch (err) {
        attempt++;
        console.error('Error processing files (attempt', attempt, '):', err);
        if (attempt > maxRetries) {
          if (err.message.includes('CORS') || err.message.includes('blocked')) {
            setError('CORS Error: The backend server is not configured to allow requests from this domain. Please contact your administrator.');
          } else if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
            setError('Network Error: Unable to connect to the server. Please check your internet connection and try again.');
          } else {
            setError(`Failed to process files: ${err.message}`);
          }
          setCanContinue(false);
          return false;
        }
        await new Promise(resolve => setTimeout(resolve, 1000 * attempt)); // Exponential backoff
      }
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setDragOver(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const rawFiles = Array.from(e.dataTransfer.files);
    console.log('Raw files from drop:', rawFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })));
    
    const primaryFilesNew = rawFiles.filter(file => {
      const ext = file.name.toLowerCase().split('.').pop();
      return validPrimaryExtensions.includes(ext) && file.size <= maxFileSize;
    });
    const supportingFilesNew = rawFiles.filter(file => {
      const ext = file.name.toLowerCase().split('.').pop();
      return ['pdf', 'ppt', 'pptx', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'msg'].includes(ext) && file.size <= maxFileSize;
    });

    if (primaryFilesNew.length > 0) {
      setPrimaryFiles(primaryFilesNew);
      setError(null);
      console.log('Primary files dropped:', primaryFilesNew.map(file => ({ name: file.name, size: formatFileSize(file.size) })));
    }
    if (supportingFilesNew.length > 0) {
      if (supportingFilesNew.length + supportingFiles.length > maxFiles) {
        setError(`You can upload a maximum of ${maxFiles} supporting files.`);
        console.log('Too many files, exceeding maxFiles:', maxFiles);
      } else {
        setSupportingFiles((prevFiles) => [...prevFiles, ...supportingFilesNew]);
        setError(null);
        console.log('Supporting files dropped:', [...supportingFiles, ...supportingFilesNew].map(file => ({ name: file.name, size: formatFileSize(file.size) })));
      }
    }
    if (rawFiles.length > 0 && primaryFilesNew.length === 0 && supportingFilesNew.length === 0) {
      setError('Please upload valid files (MSG, PDF, DOCX, PPT for primary; PDF, PPT, DOCX, JPG, PNG, GIF, BMP, TIFF, MSG for supporting).');
      console.log('Invalid files dropped');
    }
  };

  useEffect(() => {
    if (processFilesRef) {
      processFilesRef.current = handleProcessFiles;
    }
    console.log('Current state - primaryFiles:', primaryFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })), 'supportingFiles:', supportingFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })), 'selectedAttachments:', selectedAttachments);
  }, [processFilesRef, primaryFiles, supportingFiles, selectedAttachments]);

  return (
    <div className="space-y-8">
      {/* Primary File Upload Section */}
      <div className="bg-white border border-gray-200 rounded-lg">
        <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
          <h3 className="text-lg font-semibold text-gray-900 flex items-center">
            <FileText className="h-5 w-5 text-gray-600 mr-2" />
            Upload Submission Requests
          </h3>
          <p className="text-sm text-gray-600 mt-1">Upload primary files (MSG, PDF, DOCX, PPT required)</p>
        </div>
        <div className="p-6">
          <div
            className={`relative border-2 border-dashed rounded-lg p-8 transition-all duration-200 ${
              dragOver ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-gray-400'
            }`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <input
              type="file"
              accept=".msg,.pdf,.docx,.ppt,.pptx"
              multiple
              onChange={handlePrimaryFileChange}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            />
            <div className="text-center">
              <Paperclip className="mx-auto h-10 w-10 text-gray-400 mb-4" />
              <p className="text-sm font-medium text-gray-900 mb-2">
                Select files or drag and drop
              </p>
              <p className="text-xs text-gray-500">
                MSG, PDF, DOCX, or PPT files
              </p>
            </div>
          </div>
          {primaryFiles.length > 0 && (
            <div className="mt-4 space-y-2">
              {primaryFiles.map((file, idx) => (
                <div key={idx} className="p-3 bg-green-50 border border-green-200 rounded-lg flex items-center">
                  <FileText className="h-5 w-5 text-green-600 mr-3" />
                  <div className="flex-1">
                    <p className="text-sm font-medium text-green-800">{file.name}</p>
                    <p className="text-xs text-green-600">Size: {formatFileSize(file.size)}</p>
                  </div>
                  <button
                    onClick={() => handleRemovePrimaryFile(idx)}
                    className="ml-4 p-1 text-red-600 hover:text-red-800 focus:outline-none"
                    title="Remove file"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>
              ))}
            </div>
          )}
          {attachments.length > 0 && (
            <div className="mt-4">
              <h4 className="text-sm font-medium text-gray-900 mb-2">MSG File Attachments:</h4>
              <div className="space-y-2">
                {attachments.map((att, idx) => (
                  <div key={idx} className="p-3 bg-blue-50 border border-blue-200 rounded-lg flex items-center">
                    <input
                      type="checkbox"
                      checked={!!selectedAttachments[att.filename]}
                      onChange={() => handleToggleAttachment(att.filename, att.temp_path)}
                      className="mr-3 h-4 w-4 text-blue-600"
                      disabled={!att.temp_path}
                    />
                    {isImageFile(att.filename) ? (
                      <ImageIcon className="h-5 w-5 text-blue-600 mr-3" />
                    ) : (
                      <FileIcon className="h-5 w-5 text-blue-600 mr-3" />
                    )}
                    <div className="flex-1">
                      <p className="text-sm font-medium text-blue-800">{att.filename}</p>
                      <p className="text-xs text-blue-600">Size: {att.size_mb} MB</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Supporting Files Upload Section */}
      <div className="bg-white border border-gray-200 rounded-lg">
        <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
          <h3 className="text-lg font-semibold text-gray-900 flex items-center">
            <File className="h-5 w-5 text-gray-600 mr-2" />
            Upload Supporting Documents (Optional)
          </h3>
          <p className="text-sm text-gray-600 mt-1">Upload up to {maxFiles} supporting documents (PDF, PPT, DOCX, images, or MSG)</p>
        </div>
        <div className="p-6">
          <div
            className={`relative border-2 border-dashed rounded-lg p-8 transition-all duration-200 ${
              dragOver ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-gray-400'
            }`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <input
              type="file"
              accept={accept}
              multiple
              onChange={handleSupportingFilesChange}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            />
            <div className="text-center">
              <Upload className="mx-auto h-10 w-10 text-gray-400 mb-4" />
              <p className="text-sm font-medium text-gray-900 mb-2">
                Select files or drag and drop
              </p>
              <p className="text-xs text-gray-500">
                PDF, PPT, DOCX, JPG, PNG, GIF, BMP, TIFF, or MSG files, up to {maxFiles} files
              </p>
            </div>
          </div>
          {supportingFiles.length > 0 && (
            <div className="mt-4 space-y-2">
              <h4 className="text-sm font-medium text-gray-900">Uploaded Documents:</h4>
              {supportingFiles.map((file, idx) => (
                <div key={idx} className="p-3 bg-blue-50 border border-blue-200 rounded-lg flex items-center">
                  {isImageFile(file.name) ? (
                    <ImageIcon className="h-5 w-5 text-blue-600 mr-3" />
                  ) : (
                    <FileIcon className="h-5 w-5 text-blue-600 mr-3" />
                  )}
                  <div className="flex-1">
                    <p className="text-sm font-medium text-blue-800">{file.name}</p>
                    <p className="text-xs text-blue-600">
                      {isImageFile(file.name) ? 'Image' : 'Document'} • Size: {formatFileSize(file.size)}
                    </p>
                  </div>
                  <button
                    onClick={() => handleRemoveSupportingFile(idx)}
                    className="ml-4 p-1 text-red-600 hover:text-red-800 focus:outline-none"
                    title="Remove file"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="bg-red-100 border border-red-400 rounded-lg p-4">
          <div className="flex items-start">
            <AlertCircle className="h-5 w-5 text-red-600 mr-3 mt-0.5" />
            <div>
              <h4 className="text-sm font-semibold text-red-800">Upload Error</h4>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* Processing Indicator */}
      {isProcessing && (
        <div className="bg-blue-100 border border-blue-200 rounded-lg p-4">
          <div className="flex items-center">
            <div className="animate-spin rounded-full h-5 w-5 border-2 border-blue-600 border-t-transparent mr-3"></div>
            <div>
              <h4 className="text-sm font-semibold text-blue-800">Processing Documents</h4>
              <p className="text-sm text-blue-700 mt-1">Analyzing uploaded files and extracting data...</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
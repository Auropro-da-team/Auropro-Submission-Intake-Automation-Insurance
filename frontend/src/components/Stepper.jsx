import { useState, useEffect, useRef } from 'react';
import { Shield, FileText, CheckCircle, AlertCircle, File, Image as ImageIcon } from 'lucide-react';
import Step from './Step';
import FileUploader, { formatFileSize, isImageFile } from './FileUploader';
import ErrorBoundary from './ErrorBoundary';

const sendMissingFieldsEmail = async (sender, missingFields) => {
  await new Promise((resolve) => setTimeout(resolve, 1000));
  return { success: true, message: `Email sent to ${sender} regarding ${missingFields.length} missing fields.` };
};

export default function Stepper() {
  const [activeStep, setActiveStep] = useState(0);
  const [primaryFiles, setPrimaryFiles] = useState([]);
  const [supportingFiles, setSupportingFiles] = useState([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [editedFields, setEditedFields] = useState({});
  const [emailSent, setEmailSent] = useState(false);
  const [error, setError] = useState(null);
  const [completedSteps, setCompletedSteps] = useState(new Set());
  const [canContinue, setCanContinue] = useState(false);
  const [selectedAttachments, setSelectedAttachments] = useState({});

  const processFilesRef = useRef(null);

  const steps = [
    { 
      label: 'Document Upload', 
      description: 'Upload Applications and supporting Files.',
      icon: FileText
    },
    { 
      label: 'Document Analysis', 
      description: 'Analyze the application documents.',
      icon: Shield
    },
    { 
      label: 'Data Review', 
      description: 'Review and edit extracted application details.',
      icon: CheckCircle
    },
    { 
      label: 'Validation', 
      description: 'Validate application completeness.',
      icon: AlertCircle
    },
  ];

  useEffect(() => {
    console.log('Stepper state:', {
      activeStep,
      canContinue,
      primaryFiles: primaryFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })),
      supportingFiles: supportingFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })),
      selectedAttachments,
      isProcessing,
      error
    });
  }, [activeStep, analysisResult, primaryFiles, supportingFiles, selectedAttachments, canContinue, isProcessing, error]);

  const handleProcess = async (result) => {
    try {
      console.log('Processing result:', result);
      setAnalysisResult(result);
      setEditedFields(
        Object.fromEntries(
          Object.entries(result.parsed_data.extracted_fields).map(([name, field]) => [
            name,
            field.value === 'NOT FOUND' ? '' : field.value,
          ])
        )
      );
      setCompletedSteps((prev) => new Set([...prev, 1]));
      setActiveStep(2);
    } catch (err) {
      setError('Failed to process the files. Please try again.');
      console.error('Error in handleProcess:', err);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleFieldEdit = (field, value) => {
    setEditedFields((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmitMissingFields = async () => {
    const missingFields = Object.entries(editedFields)
      .filter(([_, value]) => !value || value === 'NOT FOUND')
      .map(([name]) => name);
    if (missingFields.length === 0) {
      setCompletedSteps((prev) => new Set([...prev, 2]));
      setActiveStep(3);
      return;
    }
    setIsProcessing(true);
    setError(null);
    try {
      const result = await sendMissingFieldsEmail(analysisResult.email_data.sender, missingFields);
      setEmailSent(true);
      setCompletedSteps((prev) => new Set([...prev, 2]));
      setActiveStep(3);
    } catch (err) {
      setError('Failed to send email for missing fields.');
      console.error('Error in handleSubmitMissingFields:', err);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleNext = async () => {
    console.log('handleNext called for activeStep:', activeStep, 'canContinue:', canContinue);
    if (activeStep === 0 && !canContinue) {
      setError('Please upload at least one valid file (MSG, PDF, DOCX, PPT) to proceed.');
      return;
    }
    if (activeStep === 0 && supportingFiles.length > 5) {
      setError('You can upload a maximum of 5 supporting documents.');
      return;
    }
    if (activeStep === 1) {
      if (processFilesRef.current) {
        setIsProcessing(true);
        setError(null);
        const success = await processFilesRef.current();
        if (!success) {
          setIsProcessing(false);
          setError('Failed to process files. Please check the error message above and try again.');
          return;
        }
        return;
      } else {
        setError('Processing function not available. Please try again.');
        return;
      }
    }
    if (activeStep === 2) {
      await handleSubmitMissingFields();
      return;
    }
    if (activeStep === 3) {
      setCompletedSteps((prev) => new Set([...prev, 3]));
      return;
    }
    if (activeStep < steps.length - 1) {
      setCompletedSteps((prev) => new Set([...prev, activeStep]));
      setActiveStep(activeStep + 1);
    }
  };

  const handleBack = () => {
    if (activeStep > 0) {
      setActiveStep(activeStep - 1);
      if (activeStep === 3) {
        setEmailSent(false);
      }
    }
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

  const renderStepContent = (step) => {
    switch (step) {
      case 0:
        return (
          <FileUploader
            onProcess={handleProcess}
            error={error}
            setError={setError}
            isProcessing={isProcessing}
            primaryFiles={primaryFiles}
            setPrimaryFiles={setPrimaryFiles}
            supportingFiles={supportingFiles}
            setSupportingFiles={setSupportingFiles}
            processFilesRef={processFilesRef}
            accept="application/pdf,application/vnd.ms-powerpoint,application/vnd.openxmlformats-officedocument.presentationml.presentation,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document,image/jpeg,image/png,image/gif,image/bmp,image/tiff,application/vnd.ms-outlook"
            maxFiles={5}
            recipientEmail={analysisResult?.email_data?.sender || null}
            onCanContinue={setCanContinue}
            selectedAttachments={selectedAttachments}
            setSelectedAttachments={setSelectedAttachments}
          />
        );
      case 1:
        console.log('Rendering Step 1 - primaryFiles:', primaryFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })), 'supportingFiles:', supportingFiles.map(file => ({ name: file.name, size: formatFileSize(file.size) })), 'selectedAttachments:', selectedAttachments);
        return (
          <div className="bg-white border border-gray-200 rounded-lg p-8">
            <div className="text-center">
              <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-blue-50 border-2 border-blue-200 mb-6">
                <Shield className="h-8 w-8 text-blue-600" />
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-4">Document Analysis in Progress</h3>
              <div className="space-y-4 text-sm text-gray-600 mb-6 max-w-2xl mx-auto">
                <div className="space-y-2">
                  <h4 className="font-medium text-gray-900 text-left">Uploaded Files:</h4>
                  {/* Primary Files */}
                  {primaryFiles.length > 0 ? (
                    primaryFiles.map((file, idx) => (
                      <div key={idx} className="p-3 bg-gray-50 border border-gray-200 rounded-lg flex items-center">
                        <FileText className="h-5 w-5 text-gray-600 mr-3" />
                        <div className="flex-1">
                          <p className="text-sm font-medium text-gray-800">{file.name}</p>
                          <p className="text-xs text-gray-600">
                            {file.name.toLowerCase().endsWith('.msg') ? 'MSG File' : 'Document'} • Size: {formatFileSize(file.size)}
                          </p>
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="p-3 bg-gray-50 border border-gray-200 rounded-lg">
                      <p className="text-sm text-gray-600">No primary files uploaded</p>
                    </div>
                  )}
                  {/* MSG Attachments */}
                  {Object.keys(selectedAttachments).length > 0 && (
                    <div className="mt-4">
                      <h4 className="font-medium text-gray-900 text-left mb-2">MSG Attachments to Process:</h4>
                      {Object.entries(selectedAttachments).map(([filename, tempPath], idx) => (
                        <div key={idx} className="p-3 bg-blue-50 border border-blue-200 rounded-lg flex items-center">
                          <input
                            type="checkbox"
                            checked={!!selectedAttachments[filename]}
                            onChange={() => handleToggleAttachment(filename, tempPath)}
                            className="mr-3 h-4 w-4 text-blue-600"
                          />
                          {isImageFile(filename) ? (
                            <ImageIcon className="h-5 w-5 text-blue-600 mr-3" />
                          ) : (
                            <File className="h-5 w-5 text-blue-600 mr-3" />
                          )}
                          <div className="flex-1">
                            <p className="text-sm font-medium text-blue-600">{filename}</p>
                            <p className="text-xs text-blue-600">
                              {isImageFile(filename) ? 'Image' : 'Document'}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                  {/* Supporting Files */}
                  {supportingFiles.length > 0 ? (
                    supportingFiles.map((file, idx) => (
                      <div key={idx} className="p-3 bg-gray-50 border border-gray-200 rounded-lg flex items-center">
                        {isImageFile(file.name) ? (
                          <ImageIcon className="h-5 w-5 text-gray-600 mr-3" />
                        ) : (
                          <File className="h-5 w-5 text-gray-600 mr-3" />
                        )}
                        <div className="flex-1">
                          <p className="text-sm font-medium text-gray-800">{file.name}</p>
                          <p className="text-xs text-gray-600">
                            {isImageFile(file.name) ? 'Image' : 'Document'} • Size: {formatFileSize(file.size)}
                          </p>
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="p-3 bg-gray-50 border border-gray-200 rounded-lg">
                      <p className="text-sm text-gray-600">No supporting files uploaded</p>
                    </div>
                  )}
                </div>
              </div>
              {isProcessing && (
                <div className="flex items-center justify-center space-x-3">
                  <div className="animate-spin rounded-full h-6 w-6 border-2 border-blue-600 border-t-transparent"></div>
                  <span className="text-blue-600 font-medium">Processing documents...</span>
                </div>
              )}
              {error && (
                <div className="mt-4 p-4 bg-red-100 border border-red-400 rounded-lg">
                  <p className="text-sm text-red-700">{error}</p>
                </div>
              )}
            </div>
          </div>
        );
      case 2:
        return analysisResult ? (
          <div className="space-y-8">
            {/* Email Information Panel */}
            <div className="bg-white border border-gray-200 rounded-lg">
              <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
                <h3 className="text-lg font-semibold text-gray-900 flex items-center">
                  <FileText className="h-5 w-5 text-gray-600 mr-2" />
                  Submission Details
                </h3>
              </div>
              <div className="p-6">
                <dl className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div>
                    <dt className="text-sm font-medium text-gray-500 uppercase tracking-wide">Sender</dt>
                    <dd className="mt-1 text-sm text-gray-900 font-mono">{analysisResult.email_data?.sender || 'N/A'}</dd>
                  </div>
                  <div>
                    <dt className="text-sm font-medium text-gray-500 uppercase tracking-wide">Subject</dt>
                    <dd className="mt-1 text-sm text-gray-900">{analysisResult.email_data?.subject || 'N/A'}</dd>
                  </div>
                  <div>
                    <dt className="text-sm font-medium text-gray-500 uppercase tracking-wide">Date Received</dt>
                    <dd className="mt-1 text-sm text-gray-900 font-mono">
                      {analysisResult.email_data?.date 
                        ? new Date(analysisResult.email_data.date).toLocaleString('en-US', {
                            year: 'numeric',
                            month: 'long',
                            day: 'numeric',
                            hour: 'numeric',
                            minute: 'numeric',
                            hour12: true,
                            timeZone: 'Asia/Kolkata',
                          }) 
                        : 'N/A'}
                    </dd>
                  </div>
                </dl>
              </div>
            </div>

            {/* Intent Analysis Panel */}
            <div className="bg-white border border-gray-200 rounded-lg">
              <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
                <h3 className="text-lg font-semibold text-gray-900">Intent Analysis Report</h3>
              </div>
              <div className="p-6">
                {analysisResult.intent_analysis ? (
                  <dl className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {(() => {
                      const intentLines = analysisResult.intent_analysis
                        .split('\n')
                        .filter(line => line.trim())
                        .map(line => line.replace(/^\d+\.\s*/, ''));
                      const intentData = {};
                      intentLines.forEach(line => {
                        const match = line.match(/\*\*(.*?):\*\*\s*(.*)/);
                        if (match) {
                          const [, key, value] = match;
                          intentData[key.trim()] = value.trim();
                        }
                      });
                      const formattedInsuranceType = intentData['Insurance Type'] === 'Commercial' 
                        ? 'Commercial Insurance (General Liability, Professional Liability, Cyber Liability, Property, Business Interruption)'
                        : intentData['Insurance Type'] || 'N/A';
                      return (
                        <>
                          <div>
                            <dt className="text-sm font-medium text-gray-500 uppercase tracking-wide">Primary Purpose</dt>
                            <dd className="mt-1 text-sm text-gray-900">{intentData['Primary Purpose'] || 'N/A'}</dd>
                          </div>
                          <div>
                            <dt className="text-sm font-medium text-gray-500 uppercase tracking-wide">Insurance Type</dt>
                            <dd className="mt-1 text-sm text-gray-900">{formattedInsuranceType}</dd>
                          </div>
                        </>
                      );
                    })()}
                  </dl>
                ) : (
                  <p className="text-sm text-gray-700">No intent analysis available.</p>
                )}
              </div>
            </div>

            {/* ACORD 125 Fields Panel */}
            <div className="bg-white border border-gray-200 rounded-lg">
              <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
                <h3 className="text-lg font-semibold text-gray-900">ACORD 125 Field Verification</h3>
                <p className="text-sm text-gray-600 mt-1">Review and modify extracted field values as needed</p>
              </div>
              <div className="p-6">
                <div className="max-h-96 overflow-y-auto space-y-6">
                  {Object.entries(analysisResult.parsed_data?.extracted_fields || {}).map(([name, field], idx) => (
                    <div key={idx} className="border border-gray-200 rounded-lg p-4 hover:border-gray-300 transition-colors">
                      <div className="flex items-center justify-between mb-3">
                        <label className="text-sm font-semibold text-gray-900">
                          {name}
                        </label>
                        {field.is_missing && (
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800 border border-red-200">
                            Required
                          </span>
                        )}
                      </div>
                      <input
                        type="text"
                        value={editedFields[name] || ''}
                        onChange={(e) => handleFieldEdit(name, e.target.value)}
                        className={`w-full px-3 py-2 border rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors ${
                          !editedFields[name] || editedFields[name] === 'NOT FOUND' 
                            ? 'border-red-300 bg-red-50 focus:ring-red-500 focus:border-red-500' 
                            : 'border-gray-300 bg-white'
                        }`}
                        placeholder={field.value === 'NOT FOUND' ? 'Enter required value' : field.value}
                      />
                      <div className="mt-2 flex items-center justify-between text-xs">
                        <span className="text-gray-500">
                          <span className="font-medium">Source:</span> {field.source || 'N/A'}
                        </span>
                        <span className={`px-2 py-1 rounded-full font-medium ${
                          field.confidence === 'High' ? 'bg-green-100 text-green-800' :
                          field.confidence === 'Medium' ? 'bg-yellow-100 text-yellow-800' :
                          field.confidence === 'Low' ? 'bg-gray-100 text-gray-800' : ''
                        }`}>
                          {field.confidence || 'N/A'}
                        </span>
                      </div>
                    </div>
                  ))}
                  {!Object.keys(analysisResult.parsed_data?.extracted_fields || {}).length && (
                    <p className="text-sm text-red-600">Field data not available.</p>
                  )}
                </div>
              </div>
            </div>

            {/* Analysis Summary */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-white border border-gray-200 rounded-lg">
                <div className="px-6 py-4 border-b border-gray-200 bg-blue-50">
                  <h4 className="font-semibold text-gray-900">Additional Observations</h4>
                </div>
                <div className="p-6">
                  <p className="text-sm text-gray-700 leading-relaxed">{analysisResult.parsed_data?.additional_observations || 'N/A'}</p>
                </div>
              </div>
              <div className="bg-white border border-gray-200 rounded-lg">
                <div className="px-6 py-4 border-b border-gray-200 bg-amber-50">
                  <h4 className="font-semibold text-gray-900">Recommendations</h4>
                </div>
                <div className="p-6">
                  <p className="text-sm text-gray-700 leading-relaxed">{analysisResult.parsed_data?.recommendations || 'N/A'}</p>
                </div>
              </div>
            </div>

            {/* Processed Files */}
          
          </div>
        ) : (
          <div className="bg-white border border-gray-200 rounded-lg p-8 text-center">
            <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
            <p className="text-sm text-red-600">Analysis results not available.</p>
          </div>
        );
      case 3:
        return (
          <div className="bg-white border border-gray-200 rounded-lg">
            {emailSent ? (
              <div className="p-8 text-center">
                <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-green-100 border-2 border-blue-200 mb-6">
                  <CheckCircle className="h-8 w-8 text-blue-600" />
                </div>
                <h3 className="text-xl font-semibold text-gray-900 mb-4">Resubmission Request Sent</h3>
                <div className="max-w-md mx-auto">
                  <p className="text-sm text-gray-600 mb-6">
                    A formal request has been sent to <span className="font-mono font-medium text-gray-900">{analysisResult?.email_data?.sender || 'N/A'}</span> requesting the following missing information:
                  </p>
                  <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
                    <h4 className="text-sm font-semibold text-gray-900 mb-3">Missing Required Fields:</h4>
                    <ul className="space-y-2 text-left">
                      {Object.entries(editedFields || [])
                        .filter(([_, value]) => !value || value === 'NOT FOUND')
                        .map(([name], idx) => (
                          <li key={idx} className="text-sm text-gray-700 flex items-center">
                            <div className="w-1.5 h-1.5 bg-red-500 rounded-full mr-3" />
                            {name}
                          </li>
                        ))}
                    </ul>
                  </div>
                </div>
              </div>
            ) : (
              <div className="p-8 text-center">
                <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-blue-100 border-2 border-blue-200 mb-6">
                  <CheckCircle className="h-8 w-8 text-blue-600" />
                </div>
                <h3 className="text-xl font-semibold text-gray-900 mb-4">Application Validation Complete</h3>
                <p className="text-sm text-gray-600 max-w-md mx-auto">
                  All required information has been successfully provided and validated. The ACORD 125 application is ready for underwriting review.
                </p>
              </div>
            )}
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <div className="max-w-6xl mx-auto">
      {/* Header */}
      <div className="bg-white border border-gray-200 rounded-lg mb-8 shadow-sm">
        <div className="px-8 py-6 border-b border-gray-200 bg-gradient-to-r from-slate-50 to-gray-50">
          <div className="flex items-center justify-between">
            <div className="flex-1">
              <h1 className="text-2xl font-semibold text-gray-900">Submission Intake Automation</h1>
              <p className="text-sm text-gray-600 mt-1">ACORD 125 Commercial Lines Application Processing</p>
            </div>
            <img
              src="/logo.png"
              alt="Company Logo"
              className="h-auto w-24"
            />
          </div>
        </div>
        <style>
          {`
            @keyframes spin {
              to { transform: rotate(360deg); }
            }
            .animate-spin {
              animation: spin 1s linear infinite;
            }
          `}
        </style>
        {/* Progress Steps */}
        <div className="px-8 py-6">
          <div className="flex justify-between items-center">
            {steps.map((step, index) => (
              <Step
                key={index}
                index={index}
                activeStep={activeStep}
                label={step.label}
                description={step.description}
                completed={completedSteps.has(index)}
                icon={step.icon}
              />
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="mb-8">
        <ErrorBoundary>{renderStepContent(activeStep)}</ErrorBoundary>
      </div>

      {/* Navigation */}
      <div className="bg-white border border-gray-200 rounded-lg p-6 shadow-sm">
        <div className="flex justify-between items-center">
          <button
            onClick={handleBack}
            disabled={activeStep === 0}
            className="px-6 py-2.5 bg-white border border-gray-300 text-gray-700 rounded-md font-medium disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50 hover:border-gray-400 transition-colors focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2"
          >
            Previous Step
          </button>
          <div className="text-sm text-gray-500">
            Step {activeStep + 1} of {steps.length}
          </div>
          <button
            onClick={handleNext}
            disabled={isProcessing || (activeStep === 0 && !canContinue)}
            className="px-6 py-2.5 bg-blue-600 text-white rounded-md font-medium disabled:bg-gray-400 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-blue-700 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 flex items-center"
          >
            {isProcessing ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent mr-2" />
                Processing...
              </>
            ) : (
              <>
                {activeStep === steps.length - 1
                  ? 'Complete Process'
                  : activeStep === 1
                  ? 'Begin Analysis'
                  : activeStep === 2
                  ? 'Submit for Review'
                  : 'Continue'}
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
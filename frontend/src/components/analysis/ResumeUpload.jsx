import React, { useRef, useState } from 'react';
import { UploadCloud, FileText, X, AlertCircle, CheckCircle2 } from 'lucide-react';

const MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024; // 5 MB limit

/**
 * Formats byte size into a readable KB or MB string.
 */
function formatFileSize(bytes) {
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

/**
 * Reusable PDF Resume Upload dropzone with drag-and-drop and client-side validation.
 */
export default function ResumeUpload({
  file,
  onFileChange,
  error,
  onError,
  disabled = false,
}) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);

  const validateAndSelect = (selectedFile) => {
    if (!selectedFile || disabled) return;

    const isPdf =
      selectedFile.type === 'application/pdf' ||
      selectedFile.name.toLowerCase().endsWith('.pdf');

    if (!isPdf) {
      onError('Please upload a valid PDF file (.pdf).');
      onFileChange(null);
      return;
    }

    if (selectedFile.size > MAX_FILE_SIZE_BYTES) {
      onError('File is too large. Maximum allowed size is 5 MB.');
      onFileChange(null);
      return;
    }

    if (selectedFile.size === 0) {
      onError('The selected PDF file appears to be empty.');
      onFileChange(null);
      return;
    }

    onError('');
    onFileChange(selectedFile);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const droppedFile = e.dataTransfer.files?.[0];
    validateAndSelect(droppedFile);
  };

  const handleInputChange = (e) => {
    const selectedFile = e.target.files?.[0];
    validateAndSelect(selectedFile);
    // Allow re-selecting the same file after removing it
    e.target.value = '';
  };

  const handleRemove = () => {
    onFileChange(null);
    onError('');
  };

  return (
    <div className="space-y-2">
      <label className="block text-sm font-medium text-slate-200">
        Resume (PDF) <span className="text-rose-400">*</span>
      </label>

      {!file ? (
        <div
          role="button"
          tabIndex={0}
          onClick={() => inputRef.current?.click()}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault();
              inputRef.current?.click();
            }
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={`group flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-all duration-200 ${
            isDragging
              ? 'border-blue-500 bg-blue-500/10'
              : error
              ? 'border-rose-500/60 bg-rose-500/5 hover:border-rose-400'
              : 'border-slate-700/90 bg-slate-900/50 hover:border-blue-500/60 hover:bg-slate-900/80'
          }`}
        >
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-slate-700/80 bg-slate-800/80 text-blue-400 transition-transform duration-200 group-hover:scale-105">
            <UploadCloud className="h-6 w-6" />
          </div>
          <p className="text-sm font-medium text-slate-200">
            <span className="text-blue-400">Click to upload</span> or drag and drop
          </p>
          <p className="mt-1 text-xs text-slate-400">
            PDF format only • Maximum size 5 MB
          </p>
        </div>
      ) : (
        <div className="flex items-center justify-between gap-3 rounded-xl border border-emerald-500/30 bg-emerald-500/5 px-4 py-3.5">
          <div className="flex items-center gap-3 min-w-0">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400">
              <FileText className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <p className="truncate text-sm font-medium text-slate-100">
                  {file.name}
                </p>
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
              </div>
              <p className="text-xs text-slate-400">
                {formatFileSize(file.size)} • Ready for backend extraction
              </p>
            </div>
          </div>

          <button
            type="button"
            disabled={disabled}
            onClick={handleRemove}
            className="rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-slate-800 hover:text-rose-400 disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
            aria-label="Remove uploaded resume"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,application/pdf"
        disabled={disabled}
        onChange={handleInputChange}
        className="hidden"
      />

      {error && (
        <p className="flex items-center gap-1.5 text-xs text-rose-400" role="alert">
          <AlertCircle className="h-3.5 w-3.5 shrink-0" />
          {error}
        </p>
      )}
    </div>
  );
}

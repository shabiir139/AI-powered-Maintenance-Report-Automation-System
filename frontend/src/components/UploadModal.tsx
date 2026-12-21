import { useRef, useState, type DragEvent } from "react";
import { AlertCircle, CheckCircle2, FileUp, Loader2, X } from "lucide-react";
import { api } from "../api/client";
import type { ReportUploadResponse } from "../types/maintenance";

interface UploadModalProps {
  open: boolean;
  onClose: () => void;
  onUploaded: (result: ReportUploadResponse) => void;
}

export function UploadModal({ open, onClose, onUploaded }: UploadModalProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  if (!open) return null;

  const handleFile = async (file: File) => {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please select a valid .pdf maintenance report.");
      return;
    }
    setError(null);
    setSuccess(null);
    setUploading(true);
    try {
      const result = await api.uploadReport(file);
      setSuccess(result.message);
      onUploaded(result);
      setTimeout(() => {
        setSuccess(null);
        onClose();
      }, 900);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files?.[0];
    if (file) void handleFile(file);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 backdrop-blur-xs p-4">
      <div className="card w-full max-w-lg p-6 shadow-xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Upload Maintenance Report</h2>
            <p className="mt-1 text-sm text-slate-500">
              Extracts structured equipment faults, summarizes via LLM, stores in PostgreSQL, and
              updates recurring problem clusters.
            </p>
          </div>
          <button
            onClick={onClose}
            disabled={uploading}
            className="rounded-md p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => !uploading && inputRef.current?.click()}
          className={`mt-5 rounded-xl border-2 border-dashed p-8 text-center cursor-pointer transition-colors ${
            dragging
              ? "border-brand-500 bg-brand-50"
              : "border-slate-300 hover:border-brand-500 hover:bg-slate-50"
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept="application/pdf,.pdf"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void handleFile(file);
              e.target.value = "";
            }}
          />

          {uploading ? (
            <div className="flex flex-col items-center gap-2 text-brand-600">
              <Loader2 className="h-8 w-8 animate-spin" />
              <p className="text-sm font-medium">Parsing PDF, summarizing & clustering...</p>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2">
              <div className="h-12 w-12 rounded-full bg-brand-50 flex items-center justify-center text-brand-600">
                <FileUp className="h-6 w-6" />
              </div>
              <p className="text-sm font-medium text-slate-800">
                Drop a PDF report here, or <span className="text-brand-600">browse files</span>
              </p>
              <p className="text-xs text-slate-500">Text-based PDF reports up to 20 MB</p>
            </div>
          )}
        </div>

        {error ? (
          <div className="mt-4 flex items-start gap-2 rounded-lg bg-rose-50 px-3 py-2.5 text-sm text-rose-700">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        ) : null}

        {success ? (
          <div className="mt-4 flex items-start gap-2 rounded-lg bg-emerald-50 px-3 py-2.5 text-sm text-emerald-700">
            <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{success}</span>
          </div>
        ) : null}
      </div>
    </div>
  );
}

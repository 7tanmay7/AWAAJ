"use client";

import React, { useState } from "react";
import { FileUp, Type } from "lucide-react";
import { awaazApi } from "@/services/api";
import { useAccessibility } from "@/hooks/useAccessibility";
import type { DocumentItem } from "@/types";

interface DocumentUploadProps {
  onUploaded: (doc: DocumentItem, duplicate: boolean, message: string) => void;
}

export function DocumentUpload({ onUploaded }: DocumentUploadProps) {
  const { language, announce } = useAccessibility();
  const [mode, setMode] = useState<"file" | "paste">("file");
  const [title, setTitle] = useState("");
  const [pastedText, setPastedText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFileSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please choose a PDF, JPG, PNG, or TXT file first.");
      return;
    }
    setUploading(true);
    setError(null);
    announce("Uploading and processing document. Please wait.");
    try {
      const res = await awaazApi.uploadDocument(selectedFile, title);
      setSelectedFile(null);
      setTitle("");
      announce(res.message);
      onUploaded(res.document, res.duplicate_detected, res.message);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Upload failed.";
      setError(msg);
      announce(msg);
    } finally {
      setUploading(false);
    }
  };

  const handlePasteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || pastedText.trim().length < 10) {
      setError("Please enter a short title and at least 10 characters of text.");
      return;
    }
    setUploading(true);
    setError(null);
    announce("Processing pasted text. Please wait.");
    try {
      const res = await awaazApi.pasteDocument(title.trim(), pastedText.trim(), language);
      setTitle("");
      setPastedText("");
      announce(res.message);
      onUploaded(res.document, res.duplicate_detected, res.message);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Could not save text.";
      setError(msg);
      announce(msg);
    } finally {
      setUploading(false);
    }
  };

  return (
    <section
      aria-label="Add a document"
      className="rounded-[20px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-6 space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.1em] text-awaaz-muted">
            Document Intake
          </p>
          <h2 className="font-serif text-3xl tracking-[-0.02em]">
            Add a document <span className="italic">or message</span>
          </h2>
          <p className="text-sm text-awaaz-muted">
            Supports PDF, scanned PDF, JPG/PNG photos, or pasted SMS/letter text.
          </p>
        </div>

        <div
          className="flex gap-1 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-1"
          role="tablist"
          aria-label="Input method"
        >
          <button
            type="button"
            role="tab"
            aria-selected={mode === "file"}
            onClick={() => {
              setMode("file");
              setError(null);
            }}
            className={`flex min-h-[44px] items-center gap-2 rounded-[8px] px-4 font-bold transition ${
              mode === "file"
                ? "bg-awaaz-primary text-awaaz-primaryText border border-awaaz-border"
                : "text-awaaz-text hover:bg-awaaz-sand"
            }`}
          >
            <FileUp className="h-4 w-4" aria-hidden="true" />
            <span>Upload File</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={mode === "paste"}
            onClick={() => {
              setMode("paste");
              setError(null);
            }}
            className={`flex min-h-[44px] items-center gap-2 rounded-[8px] px-4 font-bold transition ${
              mode === "paste"
                ? "bg-awaaz-primary text-awaaz-primaryText border border-awaaz-border"
                : "text-awaaz-text hover:bg-awaaz-sand"
            }`}
          >
            <Type className="h-4 w-4" aria-hidden="true" />
            <span>Paste Text</span>
          </button>
        </div>
      </div>

      {mode === "file" ? (
        <form onSubmit={(e) => void handleFileSubmit(e)} className="space-y-4">
          <div>
            <label htmlFor="doc-title-file" className="block font-bold mb-1">
              Document Name (optional)
            </label>
            <input
              id="doc-title-file"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., CityCare Discharge Summary"
              className="w-full min-h-[48px] rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-3 py-2 text-awaaz-text"
            />
          </div>

          <div>
            <label htmlFor="doc-file-input" className="block font-bold mb-1">
              Choose PDF, Photo (JPG/PNG), or Text file
            </label>
            <input
              id="doc-file-input"
              type="file"
              accept=".pdf,.jpg,.jpeg,.png,.txt,application/pdf,image/jpeg,image/png,text/plain"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="block w-full rounded-[12px] border-[1.5px] border-dashed border-awaaz-border bg-awaaz-surface p-4 font-semibold"
            />
          </div>

          <button
            type="submit"
            disabled={uploading}
            className="min-h-[52px] w-full sm:w-auto rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-6 py-2.5 text-base font-bold text-awaaz-primaryText disabled:opacity-50"
          >
            {uploading ? "Reading & Indexing Document..." : "Upload & Understand"}
          </button>
        </form>
      ) : (
        <form onSubmit={(e) => void handlePasteSubmit(e)} className="space-y-4">
          <div>
            <label htmlFor="doc-title-paste" className="block font-bold mb-1">
              Title
            </label>
            <input
              id="doc-title-paste"
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Bank SMS or Clinic Prescription"
              className="w-full min-h-[48px] rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-3 py-2 text-awaaz-text"
            />
          </div>

          <div>
            <label htmlFor="doc-text-paste" className="block font-bold mb-1">
              Paste the text here
            </label>
            <textarea
              id="doc-text-paste"
              rows={5}
              required
              value={pastedText}
              onChange={(e) => setPastedText(e.target.value)}
              placeholder="Paste hospital instructions, SMS alert, or notice..."
              className="w-full rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-3 text-awaaz-text"
            />
          </div>

          <button
            type="submit"
            disabled={uploading}
            className="min-h-[52px] w-full sm:w-auto rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-6 py-2.5 text-base font-bold text-awaaz-primaryText disabled:opacity-50"
          >
            {uploading ? "Saving & Indexing..." : "Save & Understand"}
          </button>
        </form>
      )}

      {error && (
        <div
          role="alert"
          className="rounded-[10px] border-[1.5px] border-red-700 bg-red-50 p-3 text-red-900 font-bold"
        >
          {error}
        </div>
      )}
    </section>
  );
}

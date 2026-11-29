"use client";

import React, { useState } from "react";
import { Eye, MessageSquareHeart, RefreshCw, Trash2 } from "lucide-react";
import { awaazApi } from "@/services/api";
import { useAccessibility } from "@/hooks/useAccessibility";
import { UI_COPY } from "@/lib/i18n";
import type { DocumentItem, DocumentPageItem } from "@/types";

interface DocumentListProps {
  documents: DocumentItem[];
  onExplain: (doc: DocumentItem) => void;
  onRefresh: () => void;
}

export function DocumentList({ documents, onExplain, onRefresh }: DocumentListProps) {
  const { language } = useAccessibility();
  const t = UI_COPY[language].documents;
  const [inspectDoc, setInspectDoc] = useState<DocumentItem | null>(null);
  const [pages, setPages] = useState<DocumentPageItem[]>([]);
  const [busyId, setBusyId] = useState<string | null>(null);

  const handleInspect = async (doc: DocumentItem) => {
    if (inspectDoc?.id === doc.id) {
      setInspectDoc(null);
      return;
    }
    setBusyId(doc.id);
    try {
      const p = await awaazApi.getDocumentPages(doc.id);
      setPages(p);
      setInspectDoc(doc);
    } finally {
      setBusyId(null);
    }
  };

  const handleReprocess = async (doc: DocumentItem) => {
    setBusyId(doc.id);
    try {
      await awaazApi.reprocessDocument(doc.id, true);
      onRefresh();
    } finally {
      setBusyId(null);
    }
  };

  const handleDelete = async (doc: DocumentItem) => {
    setBusyId(doc.id);
    try {
      await awaazApi.deleteDocument(doc.id);
      if (inspectDoc?.id === doc.id) setInspectDoc(null);
      onRefresh();
    } finally {
      setBusyId(null);
    }
  };

  if (documents.length === 0) {
    return (
      <div className="rounded-[20px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-6 text-center">
        <p className="font-serif text-2xl">{t.emptyListTitle}</p>
        <p className="mt-1 text-awaaz-muted">{t.emptyListSubtitle}</p>
      </div>
    );
  }

  return (
    <section aria-label="Your documents" className="space-y-4">
      <h2 className="font-serif text-3xl tracking-[-0.02em]">
        {t.yourDocsHeading} <span className="italic">({documents.length})</span>
      </h2>
      <ul className="space-y-3">
        {documents.map((doc) => (
          <li
            key={doc.id}
            className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-5 space-y-3"
          >
            <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
              <div>
                <h3 className="text-xl font-bold">{doc.title}</h3>
                <p className="text-sm text-awaaz-muted">
                  {t.statusLabel}{" "}
                  <span
                    className={`font-bold uppercase ${doc.status === "completed"
                      ? "text-emerald-800"
                      : doc.status === "failed"
                        ? "text-red-700"
                        : "text-amber-700"
                      }`}
                  >
                    {doc.status}
                  </span>{" "}
                  • {doc.page_count}{" "}
                  {doc.page_count === 1 ? UI_COPY[language].home.pageSingular : UI_COPY[language].home.pagePlural} • {doc.chunk_count} {t.sectionsLabel}
                  {doc.ocr_used ? ` • OCR (${doc.ocr_engine || "auto"})` : ""}
                </p>
                {doc.processing_warnings.length > 0 && (
                  <p className="mt-1 text-sm font-semibold text-amber-800">
                    {t.noticeLabel} {doc.processing_warnings.join(" ")}
                  </p>
                )}
                {doc.error_message && (
                  <p role="alert" className="mt-1 text-sm font-bold text-red-700">
                    {t.errorLabel} {doc.error_message}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={doc.status !== "completed" || busyId === doc.id}
                  onClick={() => onExplain(doc)}
                  className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-4 py-2 font-bold text-awaaz-primaryText disabled:opacity-50"
                >
                  <MessageSquareHeart className="h-5 w-5" aria-hidden="true" />
                  <span>{t.askUnderstand}</span>
                </button>

                <button
                  type="button"
                  disabled={busyId === doc.id}
                  onClick={() => void handleInspect(doc)}
                  className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand px-3.5 py-2 font-bold"
                >
                  <Eye className="h-5 w-5" aria-hidden="true" />
                  <span>{inspectDoc?.id === doc.id ? t.hideText : t.viewPages}</span>
                </button>

                <button
                  type="button"
                  disabled={busyId === doc.id}
                  onClick={() => void handleReprocess(doc)}
                  aria-label={`Reprocess ${doc.title}`}
                  className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand px-3.5 py-2 font-bold"
                >
                  <RefreshCw className="h-5 w-5" aria-hidden="true" />
                  <span>{t.reprocess}</span>
                </button>

                <button
                  type="button"
                  disabled={busyId === doc.id}
                  onClick={() => void handleDelete(doc)}
                  aria-label={`Delete ${doc.title}`}
                  className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-red-700 bg-red-50 px-3.5 py-2 font-bold text-red-900"
                >
                  <Trash2 className="h-5 w-5" aria-hidden="true" />
                  <span>{t.deleteBtn}</span>
                </button>
              </div>
            </div>

            {inspectDoc?.id === doc.id && (
              <div className="rounded-[14px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-4 space-y-3">
                <h4 className="font-bold">{t.extractedPages}</h4>
                {pages.map((p) => (
                  <div
                    key={p.page_number}
                    className="rounded-[10px] border border-awaaz-border bg-awaaz-surface p-3"
                  >
                    <p className="text-xs font-bold uppercase text-awaaz-muted">
                      {t.pageLabel} {p.page_number} • {t.methodLabel} {p.extraction_method}
                      {p.ocr_confidence !== null && p.ocr_confidence !== undefined
                        ? ` • ${t.ocrConfLabel} ${Math.round(p.ocr_confidence * 100)}%`
                        : ""}
                    </p>
                    <pre className="mt-1 whitespace-pre-wrap font-sans text-sm">{p.cleaned_text}</pre>
                  </div>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

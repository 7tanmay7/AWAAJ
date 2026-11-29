"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { DocumentList } from "@/components/DocumentList";
import { DocumentUpload } from "@/components/DocumentUpload";
import { awaazApi } from "@/services/api";
import { useAccessibility } from "@/hooks/useAccessibility";
import { UI_COPY } from "@/lib/i18n";
import type { DocumentItem } from "@/types";

export default function DocumentsPage() {
  const router = useRouter();
  const { language } = useAccessibility();
  const t = UI_COPY[language].documents;
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);

  const loadDocs = useCallback(async () => {
    setLoading(true);
    try {
      const list = await awaazApi.listDocuments();
      setDocuments(list);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDocs();
  }, [loadDocs]);

  const handleExplain = async (doc: DocumentItem) => {
    const conv = await awaazApi.createConversation({
      document_id: doc.id,
      title: `Explain: ${doc.title}`,
      preferred_language: language,
    });
    router.push(`/understand/${conv.id}`);
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.1em] text-awaaz-muted">
          {t.vaultEyebrow}
        </p>
        <h1 className="font-serif text-4xl tracking-[-0.02em]">{t.heading}</h1>
        <p className="mt-1 text-awaaz-muted">{t.subtitle}</p>
      </div>

      {notice && (
        <div
          role="status"
          className="rounded-[12px] border-[1.5px] border-awaaz-border bg-awaaz-primary p-3.5 font-bold text-awaaz-primaryText"
        >
          {notice}
        </div>
      )}

      <DocumentUpload
        onUploaded={(_doc, _dup, msg) => {
          setNotice(msg);
          void loadDocs();
        }}
      />

      {loading ? (
        <p className="font-semibold text-awaaz-muted">{t.loadingDocs}</p>
      ) : (
        <DocumentList
          documents={documents}
          onExplain={(d) => void handleExplain(d)}
          onRefresh={() => void loadDocs()}
        />
      )}
    </div>
  );
}

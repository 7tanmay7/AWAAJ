"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ChatWorkspace } from "@/components/ChatWorkspace";
import { useAccessibility } from "@/hooks/useAccessibility";
import { useConversation } from "@/hooks/useConversation";
import { UI_COPY } from "@/lib/i18n";
import { awaazApi } from "@/services/api";
import type { DocumentItem } from "@/types";

export default function UnderstandConversationPage() {
  const params = useParams<{ conversationId: string }>();
  const conversationId = params.conversationId;
  const { language } = useAccessibility();
  const t = UI_COPY[language].understand;
  const { conversation, messages, latestTrace, loading, sending, error, sendMessage } =
    useConversation(conversationId);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);

  useEffect(() => {
    awaazApi
      .listDocuments()
      .then((list) => {
        setDocuments(list);
      })
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    if (conversation?.document_id) {
      setSelectedDocId(conversation.document_id);
    }
  }, [conversation?.document_id]);

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-8">
        <div
          role="status"
          className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-6 font-bold"
        >
          {t.loadingConv}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.1em] text-awaaz-muted">
            {t.eyebrow}
          </p>
          <h1 className="font-serif text-4xl tracking-[-0.02em]">
            {conversation?.title || t.defaultTitle}
          </h1>
          <p className="text-sm text-awaaz-muted">{t.subtitle}</p>
        </div>
        <Link
          href="/documents"
          className="flex min-h-[46px] items-center rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand px-4 font-bold hover:bg-white"
        >
          {t.manageDocs}
        </Link>
      </div>

      <ChatWorkspace
        documents={documents}
        selectedDocumentId={selectedDocId}
        onSelectDocument={(id) => setSelectedDocId(id || null)}
        messages={messages}
        latestTrace={latestTrace}
        sending={sending}
        error={error}
        onSend={async (p) => {
          await sendMessage(p);
        }}
      />
    </div>
  );
}

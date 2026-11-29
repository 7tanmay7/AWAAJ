"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { awaazApi } from "@/services/api";
import { useAccessibility } from "@/hooks/useAccessibility";
import { UI_COPY } from "@/lib/i18n";

export default function UnderstandRedirectPage() {
  const router = useRouter();
  const { language } = useAccessibility();
  const t = UI_COPY[language].documents;
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function initSession() {
      try {
        const [convs, docs] = await Promise.all([
          awaazApi.listConversations(),
          awaazApi.listDocuments(),
        ]);
        if (!active) return;
        if (convs.length > 0) {
          router.replace(`/understand/${convs[0].id}`);
          return;
        }
        const firstReady = docs.find((d) => d.status === "completed");
        const created = await awaazApi.createConversation({
          document_id: firstReady?.id ?? null,
          title: firstReady ? `Explain: ${firstReady.title}` : "Understand Session",
          preferred_language: language,
        });
        if (!active) return;
        router.replace(`/understand/${created.id}`);
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Could not open session.");
        }
      }
    }
    void initSession();
    return () => {
      active = false;
    };
  }, [language, router]);

  if (error) {
    return (
      <div role="alert" className="rounded-2xl border-2 border-red-600 bg-red-50 p-6 font-bold text-red-900">
        {error}
      </div>
    );
  }

  return (
    <div role="status" className="rounded-2xl border-2 border-awaaz-border bg-awaaz-surface p-6 font-bold">
      {t.openingWorkspace}
    </div>
  );
}

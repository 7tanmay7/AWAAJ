"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  CheckCircle2,
  Compass,
  FileText,
  MessageSquare,
  MessageSquareHeart,
  ShieldCheck,
} from "lucide-react";
import { awaazApi } from "@/services/api";
import { useAccessibility } from "@/hooks/useAccessibility";
import { UI_COPY } from "@/lib/i18n";
import type { ConversationItem, DocumentItem, HealthResponse } from "@/types";

export default function DashboardPage() {
  const router = useRouter();
  const { language } = useAccessibility();
  const t = UI_COPY[language].home;
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyDocId, setBusyDocId] = useState<string | null>(null);
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  useEffect(() => {
    let active = true;
    Promise.all([
      awaazApi.health().catch(() => null),
      awaazApi.listDocuments().catch(() => []),
      awaazApi.listConversations().catch(() => []),
    ])
      .then(([h, d, c]) => {
        if (!active) return;
        setHealth(h);
        setDocs(d);
        setConversations(c);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleStartUnderstanding = async (docId?: string | null, title?: string) => {
    setBusyDocId(docId || "new");
    try {
      const conv = await awaazApi.createConversation({
        document_id: docId ?? null,
        title: title ? `Explain: ${title}` : "Understand Session",
        preferred_language: language,
      });
      router.push(`/understand/${conv.id}`);
    } finally {
      setBusyDocId(null);
    }
  };

  const completedDocs = docs.filter((d) => d.status === "completed");

  return (
    <div className="flex flex-col">
      {/* Section 1: Deep Forest Green Hero */}
      <section className="bg-awaaz-forest text-awaaz-forestText px-4 pt-8 pb-14">
        <div className="mx-auto max-w-6xl space-y-8">
          <div className="max-w-3xl space-y-4">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] opacity-85">
              {t.eyebrow}
            </p>
            <h1 className="font-serif text-5xl sm:text-6xl leading-[1.03] tracking-[-0.025em]">
              {t.heroStart} <span className="italic">{t.heroItalic}</span>
            </h1>
            <p className="text-lg opacity-90 max-w-2xl">{t.heroSubtitle}</p>
            <div className="flex flex-wrap gap-3 pt-2">
              <button
                type="button"
                disabled={busyDocId !== null}
                onClick={() =>
                  void handleStartUnderstanding(
                    completedDocs[0]?.id ?? null,
                    completedDocs[0]?.title
                  )
                }
                className="flex min-h-[54px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-6 py-3 text-base font-bold text-awaaz-primaryText disabled:opacity-50"
              >
                <MessageSquareHeart className="h-5 w-5" aria-hidden="true" />
                <span>{busyDocId ? t.ctaOpening : t.ctaPrimary}</span>
              </button>
              <Link
                href="/documents"
                className="flex min-h-[54px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-6 py-3 text-base font-bold text-awaaz-text"
              >
                <FileText className="h-5 w-5" aria-hidden="true" />
                <span>{t.ctaSecondary}</span>
              </Link>
            </div>
          </div>

          {/* Before vs After Speech Showcase Card with Floating Black Waveform Pill */}
          <div className="relative rounded-[22px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-6 text-awaaz-text shadow-md">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                {t.showcaseEyebrow}
              </span>
              <div className="inline-flex items-center gap-1.5 rounded-full border border-white/80 bg-[#111111] px-4 py-1.5 text-white">
                <span className="h-2.5 w-0.5 rounded-full bg-white awaaz-bar" />
                <span className="h-4 w-0.5 rounded-full bg-white awaaz-bar [animation-delay:0.15s]" />
                <span className="h-5 w-0.5 rounded-full bg-white awaaz-bar [animation-delay:0.3s]" />
                <span className="h-3.5 w-0.5 rounded-full bg-white awaaz-bar [animation-delay:0.45s]" />
                <span className="h-4.5 w-0.5 rounded-full bg-white awaaz-bar [animation-delay:0.25s]" />
                <span className="ml-1.5 text-[11px] font-semibold uppercase tracking-[0.08em]">
                  {t.voiceReady}
                </span>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <div className="rounded-[14px] border border-awaaz-border bg-awaaz-sand p-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                  {t.step1Title}
                </p>
                <p className="mt-2 text-sm leading-relaxed">&ldquo;{t.demoRaw}&rdquo;</p>
              </div>
              <div className="rounded-[14px] border border-awaaz-border bg-white p-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                  {t.step2Title}
                </p>
                <p className="mt-2 text-sm font-semibold leading-relaxed">
                  &ldquo;{t.demoClean}&rdquo;
                </p>
              </div>
              <div className="rounded-[14px] border-[1.5px] border-awaaz-border bg-[#E9D8FD] p-4 text-[#141414]">
                <p className="text-[11px] font-bold uppercase tracking-[0.1em]">
                  {t.step3Title}
                </p>
                <p className="mt-2 text-sm font-semibold leading-relaxed">{t.demoAnswer}</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Section 2: Warm Cream — Ready Documents */}
      <section aria-label="Recent documents" className="bg-awaaz-bg px-4 py-12">
        <div className="mx-auto max-w-6xl space-y-6">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                {t.libraryEyebrow}
              </p>
              <h2 className="font-serif text-4xl tracking-[-0.02em]">
                {t.readyHeading} <span className="italic">({completedDocs.length})</span>
              </h2>
            </div>
            <Link
              href="/documents"
              className="rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand px-4 py-2 text-sm font-bold hover:bg-white"
            >
              {t.manageAllDocs}
            </Link>
          </div>

          {loading ? (
            <p className="font-semibold text-awaaz-muted">{t.loadingWorkspace}</p>
          ) : completedDocs.length === 0 ? (
            <div className="rounded-[20px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-6">
              <p className="font-serif text-2xl">{t.noDocsTitle}</p>
              <p className="mt-1 text-awaaz-muted">{t.noDocsSubtitle}</p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {completedDocs.slice(0, 4).map((doc) => (
                <div
                  key={doc.id}
                  className="flex flex-col justify-between gap-4 rounded-[20px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-5"
                >
                  <div>
                    <p className="text-[11px] font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                      {doc.source_type} • {doc.page_count}{" "}
                      {doc.page_count === 1 ? t.pageSingular : t.pagePlural}
                      {doc.ocr_used ? ` • ${t.ocrVerified}` : ""}
                    </p>
                    <h3 className="mt-1 font-serif text-2xl leading-snug">{doc.title}</h3>
                    <p className="mt-1 text-sm text-awaaz-muted">
                      {doc.chunk_count} {t.indexedSections}
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={busyDocId === doc.id}
                    onClick={() => void handleStartUnderstanding(doc.id, doc.title)}
                    className="flex min-h-[48px] items-center justify-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-4 py-2 font-bold text-awaaz-primaryText"
                  >
                    <span>{t.explainDoc}</span>
                    <ArrowRight className="h-5 w-5" aria-hidden="true" />
                  </button>
                </div>
              ))}
            </div>
          )}

          {conversations.length > 0 && (
            <div className="pt-4 space-y-3">
              <h3 className="font-serif text-2xl">{t.recentSessions}</h3>
              <ul className="grid gap-2 md:grid-cols-2">
                {conversations.slice(0, 4).map((conv) => (
                  <li key={conv.id}>
                    <Link
                      href={`/understand/${conv.id}`}
                      className="flex min-h-[50px] items-center justify-between rounded-[12px] border-[1.5px] border-awaaz-border bg-white px-4 py-2.5 font-bold hover:bg-awaaz-sand"
                    >
                      <span className="truncate pr-2">{conv.title}</span>
                      <span className="text-xs uppercase tracking-[0.08em] text-awaaz-muted">
                        {conv.preferred_language}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </section>

      {/* Section 3: Deep Forest Green — Trust & Engine Grounding */}
      <section className="bg-awaaz-forest text-awaaz-forestText px-4 py-12">
        <div className="mx-auto max-w-6xl space-y-6">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] opacity-85">
              {t.trustEyebrow}
            </p>
            <h2 className="mt-1 font-serif text-4xl tracking-[-0.02em]">
              {t.trustHeadingStart} <span className="italic">{t.trustHeadingItalic}</span>
            </h2>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-5 text-awaaz-text">
              <ShieldCheck className="h-6 w-6" aria-hidden="true" />
              <h3 className="mt-2 font-serif text-2xl">{t.trustCard1Title}</h3>
              <p className="mt-1 text-sm text-awaaz-muted">{t.trustCard1Body}</p>
            </div>
            <div className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-5 text-awaaz-text">
              <CheckCircle2 className="h-6 w-6" aria-hidden="true" />
              <h3 className="mt-2 font-serif text-2xl">{t.trustCard2Title}</h3>
              <p className="mt-1 text-sm text-awaaz-muted">{t.trustCard2Body}</p>
            </div>
            <div className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-5 text-awaaz-text">
              <MessageSquareHeart className="h-6 w-6" aria-hidden="true" />
              <h3 className="mt-2 font-serif text-2xl">{t.trustCard3Title}</h3>
              <p className="mt-1 text-sm text-awaaz-muted">{t.trustCard3Body}</p>
            </div>
          </div>

          {health && (
            <div className="rounded-[14px] border border-white/25 bg-black/20 p-4 text-sm">
              <span className="font-bold uppercase tracking-[0.08em]">{t.activeEngines} </span>
              <span>
                DB={health.database_dialect} • LLM={health.providers.llm?.provider} (
                {health.providers.llm?.model || health.providers.llm?.mode}) • Embeddings=
                {health.providers.embeddings?.provider} • STT={health.providers.stt?.provider} •
                TTS={health.providers.tts?.provider}
              </span>
            </div>
          )}
        </div>
      </section>

      {/* Section 4: Warm Cream — FAQ & Modular Platform Slots */}
      <section className="bg-awaaz-bg px-4 py-12">
        <div className="mx-auto max-w-6xl space-y-10">
          <div className="space-y-4">
            <h2 className="font-serif text-4xl tracking-[-0.02em]">
              {t.faqHeadingStart} <span className="italic">{t.faqHeadingItalic}</span>
            </h2>
            <div className="space-y-2">
              {t.faqs.map((item, idx) => {
                const isOpen = openFaq === idx;
                return (
                  <div
                    key={item.q}
                    className="rounded-[14px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-4"
                  >
                    <button
                      type="button"
                      aria-expanded={isOpen}
                      onClick={() => setOpenFaq(isOpen ? null : idx)}
                      className="flex w-full items-center justify-between text-left font-bold"
                    >
                      <span>{item.q}</span>
                      <span className="ml-4 text-xl">{isOpen ? "−" : "+"}</span>
                    </button>
                    {isOpen && <p className="mt-2 text-sm text-awaaz-muted">{item.a}</p>}
                  </div>
                );
              })}
            </div>
          </div>

          <div aria-label="AWAAZ Platform Modules" className="grid gap-4 md:grid-cols-3">
            <div className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-primary p-5 text-awaaz-primaryText">
              <div className="flex items-center gap-2 font-bold">
                <MessageSquareHeart className="h-5 w-5" aria-hidden="true" />
                <span>{t.module1Title}</span>
              </div>
              <p className="mt-2 text-sm">{t.module1Body}</p>
            </div>

            <div className="rounded-[18px] border-[1.5px] border-dashed border-awaaz-border bg-awaaz-sand p-5">
              <div className="flex items-center gap-2 font-bold">
                <MessageSquare className="h-5 w-5" aria-hidden="true" />
                <span>{t.module2Title}</span>
              </div>
              <p className="mt-2 text-sm text-awaaz-muted">{t.module2Body}</p>
            </div>

            <div className="rounded-[18px] border-[1.5px] border-dashed border-awaaz-border bg-awaaz-sand p-5">
              <div className="flex items-center gap-2 font-bold">
                <Compass className="h-5 w-5" aria-hidden="true" />
                <span>{t.module3Title}</span>
              </div>
              <p className="mt-2 text-sm text-awaaz-muted">{t.module3Body}</p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

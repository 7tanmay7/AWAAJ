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
import type { ConversationItem, DocumentItem, HealthResponse } from "@/types";

const DEMO_SPEECH = {
  raw: "Umm... doctor ne wo... uhh... Metformin 500 mg kab lene bola hai aur uhh bill mein kitna baki hai?",
  clean: "Doctor ne Metformin 500 mg kab lene bola hai aur bill mein kitna baki hai?",
  answer:
    "1. Take Metformin 500 mg twice daily (morning and night after food) for 30 days (Page 1). 2. Remaining balance due at counter: Rs. 8,500 (Bill Page 1).",
};

const FAQ_ITEMS = [
  {
    q: "What if I speak slowly, pause, or mix Hindi and English?",
    a: "AWAAZ handles pauses, Indian accents, and Hinglish code-switching. Hesitation fillers are cleaned up, while dates, amounts, and medicine dosages are flagged for your confirmation so nothing is misread.",
  },
  {
    q: "Can I use AWAAZ without speaking into a microphone?",
    a: "Yes. Every feature works completely with typed text, quick prompts, and readable numbered explanations with adjustable text sizes and High Contrast mode.",
  },
  {
    q: "Does AWAAZ invent medical advice or mix up other people's files?",
    a: "No. Every document is isolated to your user account. Answers are verified against retrieved page citations, and AWAAZ clearly states when information is missing.",
  },
];

export default function DashboardPage() {
  const router = useRouter();
  const { language } = useAccessibility();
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
              Voice-First Accessibility • Understand Module
            </p>
            <h1 className="font-serif text-5xl sm:text-6xl leading-[1.03] tracking-[-0.025em]">
              Don&apos;t decode alone, <span className="italic">just speak.</span>
            </h1>
            <p className="text-lg opacity-90 max-w-2xl">
              Upload hospital discharge papers, bills, prescriptions, or pasted notices. Ask in
              English, Hindi, or Hinglish and get calm, verified explanations with exact page
              citations.
            </p>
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
                <span>{busyDocId ? "Opening..." : "Start Voice & Text Help"}</span>
              </button>
              <Link
                href="/documents"
                className="flex min-h-[54px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-6 py-3 text-base font-bold text-awaaz-text"
              >
                <FileText className="h-5 w-5" aria-hidden="true" />
                <span>Upload or Manage Documents</span>
              </Link>
            </div>
          </div>

          {/* Before vs After Speech Showcase Card with Floating Black Waveform Pill */}
          <div className="relative rounded-[22px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-6 text-awaaz-text shadow-md">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                Live Speech Flow • Hindi, English &amp; Hinglish
              </span>
              <div className="inline-flex items-center gap-1.5 rounded-full border border-white/80 bg-[#111111] px-4 py-1.5 text-white">
                <span className="h-2.5 w-0.5 rounded-full bg-white awaaz-bar" />
                <span className="h-4 w-0.5 rounded-full bg-white awaaz-bar [animation-delay:0.15s]" />
                <span className="h-5 w-0.5 rounded-full bg-white awaaz-bar [animation-delay:0.3s]" />
                <span className="h-3.5 w-0.5 rounded-full bg-white awaaz-bar [animation-delay:0.45s]" />
                <span className="h-4.5 w-0.5 rounded-full bg-white awaaz-bar [animation-delay:0.25s]" />
                <span className="ml-1.5 text-[11px] font-semibold uppercase tracking-[0.08em]">
                  Voice Ready
                </span>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <div className="rounded-[14px] border border-awaaz-border bg-awaaz-sand p-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                  1. Natural Spoken Question
                </p>
                <p className="mt-2 text-sm leading-relaxed">&ldquo;{DEMO_SPEECH.raw}&rdquo;</p>
              </div>
              <div className="rounded-[14px] border border-awaaz-border bg-white p-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                  2. Cleaned &amp; Number-Checked
                </p>
                <p className="mt-2 text-sm font-semibold leading-relaxed">
                  &ldquo;{DEMO_SPEECH.clean}&rdquo;
                </p>
              </div>
              <div className="rounded-[14px] border-[1.5px] border-awaaz-border bg-[#E9D8FD] p-4 text-[#141414]">
                <p className="text-[11px] font-bold uppercase tracking-[0.1em]">
                  3. Grounded Page Answer
                </p>
                <p className="mt-2 text-sm font-semibold leading-relaxed">{DEMO_SPEECH.answer}</p>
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
                Your Document Library
              </p>
              <h2 className="font-serif text-4xl tracking-[-0.02em]">
                Ready to explain <span className="italic">({completedDocs.length})</span>
              </h2>
            </div>
            <Link
              href="/documents"
              className="rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand px-4 py-2 text-sm font-bold hover:bg-white"
            >
              Manage all documents
            </Link>
          </div>

          {loading ? (
            <p className="font-semibold text-awaaz-muted">Loading your workspace...</p>
          ) : completedDocs.length === 0 ? (
            <div className="rounded-[20px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-6">
              <p className="font-serif text-2xl">No documents uploaded yet.</p>
              <p className="mt-1 text-awaaz-muted">
                Go to My Documents to upload a PDF, scan, photo, or pasted note.
              </p>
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
                      {doc.source_type} • {doc.page_count} page{doc.page_count === 1 ? "" : "s"}
                      {doc.ocr_used ? " • OCR Verified" : ""}
                    </p>
                    <h3 className="mt-1 font-serif text-2xl leading-snug">{doc.title}</h3>
                    <p className="mt-1 text-sm text-awaaz-muted">
                      {doc.chunk_count} indexed sections
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={busyDocId === doc.id}
                    onClick={() => void handleStartUnderstanding(doc.id, doc.title)}
                    className="flex min-h-[48px] items-center justify-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-4 py-2 font-bold text-awaaz-primaryText"
                  >
                    <span>Explain This Document</span>
                    <ArrowRight className="h-5 w-5" aria-hidden="true" />
                  </button>
                </div>
              ))}
            </div>
          )}

          {conversations.length > 0 && (
            <div className="pt-4 space-y-3">
              <h3 className="font-serif text-2xl">Recent Sessions</h3>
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
              Grounded Trust &amp; Privacy
            </p>
            <h2 className="mt-1 font-serif text-4xl tracking-[-0.02em]">
              Your documents <span className="italic">stay yours.</span>
            </h2>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-5 text-awaaz-text">
              <ShieldCheck className="h-6 w-6" aria-hidden="true" />
              <h3 className="mt-2 font-serif text-2xl">Per-User Isolation</h3>
              <p className="mt-1 text-sm text-awaaz-muted">
                Every chunk, page, and vector search is scoped strictly to your user ID. Cross-user
                retrieval is blocked at both API and tool level.
              </p>
            </div>
            <div className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-5 text-awaaz-text">
              <CheckCircle2 className="h-6 w-6" aria-hidden="true" />
              <h3 className="mt-2 font-serif text-2xl">Citation Verified</h3>
              <p className="mt-1 text-sm text-awaaz-muted">
                Every number, dosage, and date is checked against retrieved document pages before an
                answer is shown.
              </p>
            </div>
            <div className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-5 text-awaaz-text">
              <MessageSquareHeart className="h-6 w-6" aria-hidden="true" />
              <h3 className="mt-2 font-serif text-2xl">Plain-Language Safety</h3>
              <p className="mt-1 text-sm text-awaaz-muted">
                Explains documents clearly without diagnosing conditions or inventing instructions.
              </p>
            </div>
          </div>

          {health && (
            <div className="rounded-[14px] border border-white/25 bg-black/20 p-4 text-sm">
              <span className="font-bold uppercase tracking-[0.08em]">Active Engines: </span>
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
              Good <span className="italic">questions.</span>
            </h2>
            <div className="space-y-2">
              {FAQ_ITEMS.map((item, idx) => {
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
                <span>1. UNDERSTAND (Active)</span>
              </div>
              <p className="mt-2 text-sm">
                Explain medical papers, bills, notices, and messages in simple Hindi, English, or
                Hinglish with verified page citations.
              </p>
            </div>

            <div className="rounded-[18px] border-[1.5px] border-dashed border-awaaz-border bg-awaaz-sand p-5">
              <div className="flex items-center gap-2 font-bold">
                <MessageSquare className="h-5 w-5" aria-hidden="true" />
                <span>2. EXPRESS (Modular Slot)</span>
              </div>
              <p className="mt-2 text-sm text-awaaz-muted">
                Planned module for voice, text, and visual communication cards.
              </p>
            </div>

            <div className="rounded-[18px] border-[1.5px] border-dashed border-awaaz-border bg-awaaz-sand p-5">
              <div className="flex items-center gap-2 font-bold">
                <Compass className="h-5 w-5" aria-hidden="true" />
                <span>3. NAVIGATE (Modular Slot)</span>
              </div>
              <p className="mt-2 text-sm text-awaaz-muted">
                Planned module for accessible step-by-step guidance on everyday tasks.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

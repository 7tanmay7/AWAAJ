"use client";

import React, { useState } from "react";
import { AlertTriangle, Send, ShieldAlert } from "lucide-react";
import { AudioPlayer } from "@/components/AudioPlayer";
import { CitationList } from "@/components/CitationList";
import { VoiceInterface } from "@/components/VoiceInterface";
import { useAccessibility } from "@/hooks/useAccessibility";
import { UI_COPY } from "@/lib/i18n";
import type { AgentTrace, DocumentItem, MessageItem, SupportedLanguage } from "@/types";

interface ChatWorkspaceProps {
  documents: DocumentItem[];
  selectedDocumentId: string | null;
  onSelectDocument: (id: string) => void;
  messages: MessageItem[];
  latestTrace: AgentTrace | null;
  sending: boolean;
  error: string | null;
  onSend: (params: {
    message: string;
    documentId: string | null;
    preferredLanguage: SupportedLanguage | "auto";
    inputMode: "text" | "voice";
    transcriptConfidence?: number | null;
    transcriptConfirmed?: boolean;
  }) => Promise<void>;
}

const QUICK_PROMPTS: Record<SupportedLanguage, string[]> = {
  en: [
    "Explain my medicines and when to take them",
    "What is the total bill or amount due?",
    "When is my next follow-up date?",
  ],
  hi: [
    "मेरी दवाइयाँ कब और कैसे लेनी हैं, सरल भाषा में समझाएं",
    "बिल या शुल्क की कुल राशि कितनी है?",
    "मेरी अगली डॉक्टर विजिट किस तारीख को है?",
  ],
  hinglish: [
    "Mujhe kaunsi dawai kab leni hai, simple mein samjhao",
    "Hospital bill mein kitna paisa dena baaki hai?",
    "Doctor ke paas dubara kab jaana hai?",
  ],
};

export function ChatWorkspace({
  documents,
  selectedDocumentId,
  onSelectDocument,
  messages,
  latestTrace,
  sending,
  error,
  onSend,
}: ChatWorkspaceProps) {
  const { language } = useAccessibility();
  const t = UI_COPY[language].understand;
  const docT = UI_COPY[language].home;
  const [textInput, setTextInput] = useState("");

  const handleTextSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = textInput.trim();
    if (!q || sending) return;
    setTextInput("");
    await onSend({
      message: q,
      documentId: selectedDocumentId,
      preferredLanguage: language,
      inputMode: "text",
      transcriptConfirmed: true,
    });
  };

  return (
    <div className="space-y-5">
      <div className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-4">
        <label htmlFor="active-doc-select" className="block text-sm font-bold uppercase tracking-[0.08em] text-awaaz-muted mb-1.5">
          {t.activeDocLabel}
        </label>
        <select
          id="active-doc-select"
          value={selectedDocumentId || ""}
          onChange={(e) => onSelectDocument(e.target.value)}
          className="w-full min-h-[48px] rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-3 py-2 font-semibold text-awaaz-text"
        >
          <option value="">{t.selectDocPlaceholder}</option>
          {documents
            .filter((d) => d.status === "completed")
            .map((d) => (
              <option key={d.id} value={d.id}>
                {d.title} ({d.page_count}{" "}
                {d.page_count === 1 ? docT.pageSingular : docT.pagePlural})
              </option>
            ))}
        </select>
      </div>

      <VoiceInterface
        language={language}
        disabled={sending}
        onSubmitQuery={async ({ text, inputMode, confidence, confirmed }) => {
          await onSend({
            message: text,
            documentId: selectedDocumentId,
            preferredLanguage: language,
            inputMode,
            transcriptConfidence: confidence,
            transcriptConfirmed: confirmed,
          });
        }}
      />

      <form
        onSubmit={(e) => void handleTextSubmit(e)}
        className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-5 space-y-3"
      >
        <label htmlFor="question-input" className="block text-lg font-bold">
          {t.orTypeLabel}
        </label>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            id="question-input"
            type="text"
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
            placeholder={t.questionPlaceholder}
            className="flex-1 min-h-[52px] rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand px-4 py-2 text-awaaz-text"
          />
          <button
            type="submit"
            disabled={sending || !textInput.trim()}
            className="flex min-h-[52px] items-center justify-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-6 py-2 font-bold text-awaaz-primaryText disabled:opacity-50"
          >
            <Send className="h-5 w-5" aria-hidden="true" />
            <span>{sending ? t.checkingBtn : t.askBtn}</span>
          </button>
        </div>

        <div className="flex flex-wrap gap-2 pt-1">
          {QUICK_PROMPTS[language].map((prompt) => (
            <button
              key={prompt}
              type="button"
              disabled={sending}
              onClick={() =>
                void onSend({
                  message: prompt,
                  documentId: selectedDocumentId,
                  preferredLanguage: language,
                  inputMode: "text",
                  transcriptConfirmed: true,
                })
              }
              className="min-h-[40px] rounded-[10px] border border-awaaz-border bg-awaaz-sand px-3 py-1.5 text-sm font-semibold text-awaaz-text hover:bg-white"
            >
              {prompt}
            </button>
          ))}
        </div>
      </form>

      {error && (
        <div
          role="alert"
          className="rounded-[14px] border-[1.5px] border-red-700 bg-red-50 p-4 font-bold text-red-900"
        >
          {error}
        </div>
      )}

      {sending && (
        <div
          role="status"
          aria-live="polite"
          className="rounded-[16px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-4 font-bold"
        >
          {t.readingStatus}
        </div>
      )}

      <section aria-label="Conversation history" className="space-y-4">
        {messages.map((msg) => {
          if (msg.role === "user") {
            return (
              <article
                key={msg.id}
                className="ml-auto max-w-3xl rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-forest p-4 text-awaaz-forestText"
              >
                <p className="text-[11px] font-bold uppercase tracking-[0.1em] opacity-85">
                  {t.youLabel} ({msg.input_mode})
                </p>
                <p className="mt-1 text-lg font-semibold">{msg.raw_content}</p>
              </article>
            );
          }

          const s = msg.structured_response;
          if (!s) {
            return (
              <article
                key={msg.id}
                className="rounded-[18px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-4"
              >
                <p>{msg.raw_content}</p>
              </article>
            );
          }

          return (
            <article
              key={msg.id}
              className="rounded-[20px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-6 space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full border border-awaaz-border bg-awaaz-sand px-3 py-1 text-xs font-bold uppercase tracking-[0.08em]">
                  {s.response_type.replace("_", " ")} • {s.language}
                </span>
                <span className="text-xs font-bold text-awaaz-muted">
                  {s.provider_mode === "live" ? t.liveAiBadge : t.fallbackBadge}
                  {s.grounding_verified ? ` • ${t.verifiedBadge}` : ""}
                </span>
              </div>

              <h3 className="font-serif text-2xl leading-snug">{s.summary}</h3>

              {s.simple_points.length > 0 && (
                <ol className="list-decimal space-y-2 pl-6 text-lg">
                  {s.simple_points.map((pt, idx) => (
                    <li key={idx} className="leading-relaxed">
                      {pt}
                    </li>
                  ))}
                </ol>
              )}

              {s.action_steps.length > 0 && (
                <div className="rounded-[14px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-4 space-y-2">
                  <h4 className="text-xs font-bold uppercase tracking-[0.1em] text-awaaz-muted">
                    {t.whatToDoNext}
                  </h4>
                  <ol className="space-y-2">
                    {s.action_steps.map((step) => (
                      <li
                        key={step.step_number}
                        className={`rounded-[10px] p-2.5 font-semibold ${step.emphasis === "warning"
                          ? "border-[1.5px] border-amber-700 bg-amber-50 text-amber-950"
                          : "bg-awaaz-surface border border-awaaz-border"
                          }`}
                      >
                        <span className="font-bold">{step.step_number}. </span>
                        {step.instruction}
                      </li>
                    ))}
                  </ol>
                </div>
              )}

              {s.uncertainty_note && (
                <div
                  role="note"
                  className="flex items-start gap-2 rounded-[12px] border-[1.5px] border-amber-700 bg-amber-50 p-3 text-amber-950"
                >
                  <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
                  <p className="text-sm font-bold">{s.uncertainty_note}</p>
                </div>
              )}

              <AudioPlayer text={s.spoken_text} language={s.language} />

              <CitationList citations={s.citations} />

              <div className="flex items-start gap-2 pt-1 text-xs font-semibold text-awaaz-muted">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <p>{s.safety_disclaimer}</p>
              </div>
            </article>
          );
        })}
      </section>

      {latestTrace && (
        <details className="rounded-[16px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-4">
          <summary className="cursor-pointer font-bold">
            {t.agentTraceLabel} ({latestTrace.trace_id}) — {latestTrace.latency_ms} ms
          </summary>
          <div className="mt-3 space-y-2 text-sm">
            <p className="font-semibold">
              Provider: {latestTrace.provider_name} ({latestTrace.model_name}, mode={latestTrace.provider_mode}) • Tokens: {latestTrace.total_tokens}
            </p>
            <ul className="list-disc pl-5 space-y-1">
              {latestTrace.tool_calls.map((tc, idx) => (
                <li key={idx}>
                  <span className="font-bold">{tc.tool_name}</span> [{tc.status}, {tc.latency_ms} ms]: {tc.summary}
                </li>
              ))}
            </ul>
          </div>
        </details>
      )}
    </div>
  );
}

"use client";

import React, { useState } from "react";
import { CheckCircle2, Mic, Sparkles, Square } from "lucide-react";
import { useMicrophone } from "@/hooks/useMicrophone";
import type { SupportedLanguage } from "@/types";

interface VoiceInterfaceProps {
  language: SupportedLanguage;
  disabled?: boolean;
  onSubmitQuery: (params: {
    text: string;
    inputMode: "voice";
    confidence: number;
    confirmed: boolean;
  }) => Promise<void>;
}

export function VoiceInterface({ language, disabled, onSubmitQuery }: VoiceInterfaceProps) {
  const {
    status,
    liveTranscript,
    errorMessage,
    sttResult,
    startRecording,
    stopRecording,
    resetVoiceState,
  } = useMicrophone(language);

  const [editableTranscript, setEditableTranscript] = useState("");
  const [needsReview, setNeedsReview] = useState(false);

  const handleToggleMic = async () => {
    if (status === "listening") {
      const res = await stopRecording();
      if (res && res.transcript) {
        setEditableTranscript(res.transcript);
        if (res.needs_confirmation) {
          setNeedsReview(true);
        } else {
          await onSubmitQuery({
            text: res.transcript,
            inputMode: "voice",
            confidence: res.confidence,
            confirmed: true,
          });
          resetVoiceState();
        }
      } else if (liveTranscript.trim()) {
        setEditableTranscript(liveTranscript.trim());
        setNeedsReview(true);
      }
    } else {
      setNeedsReview(false);
      await startRecording();
    }
  };

  const handleConfirmTranscript = async () => {
    const cleaned = editableTranscript.trim();
    if (!cleaned) return;
    await onSubmitQuery({
      text: cleaned,
      inputMode: "voice",
      confidence: sttResult?.confidence ?? 0.85,
      confirmed: true,
    });
    setNeedsReview(false);
    setEditableTranscript("");
    resetVoiceState();
  };

  return (
    <section
      aria-label="Voice input controls"
      className="rounded-[20px] border-[1.5px] border-awaaz-border bg-awaaz-forest p-5 text-awaaz-forestText space-y-4"
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.1em] opacity-80">
            Voice-First Speech Studio
          </p>
          <h2 className="mt-0.5 font-serif text-3xl tracking-[-0.02em]">
            Don&apos;t type, <span className="italic">just speak.</span>
          </h2>
          <p className="mt-1 text-sm opacity-90">
            Speak naturally in English, Hindi, or Hinglish. Filler words are cleaned automatically while keeping numbers exact.
          </p>
        </div>

        <button
          type="button"
          disabled={disabled || status === "processing"}
          onClick={() => void handleToggleMic()}
          aria-pressed={status === "listening"}
          className={`flex min-h-[56px] min-w-[210px] items-center justify-center gap-3 rounded-[10px] border-[1.5px] border-awaaz-border px-6 py-3 text-base font-bold transition ${
            status === "listening"
              ? "bg-red-600 text-white"
              : "bg-awaaz-primary text-awaaz-primaryText hover:opacity-95"
          } disabled:opacity-50`}
        >
          {status === "listening" ? (
            <>
              <Square className="h-5 w-5" aria-hidden="true" />
              <span>Stop &amp; Transcribe</span>
            </>
          ) : (
            <>
              <Mic className="h-5 w-5" aria-hidden="true" />
              <span>{status === "processing" ? "Refining Speech..." : "Tap to Speak"}</span>
            </>
          )}
        </button>
      </div>

      {status === "listening" && (
        <div
          role="status"
          aria-live="polite"
          className="flex flex-col items-center gap-3 rounded-[16px] border border-white/25 bg-[#111111] p-4 text-white"
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-white/70 bg-[#111111] px-4 py-1.5">
            <span className="h-3 w-1 rounded-full bg-white awaaz-bar" />
            <span className="h-5 w-1 rounded-full bg-white awaaz-bar [animation-delay:0.15s]" />
            <span className="h-7 w-1 rounded-full bg-white awaaz-bar [animation-delay:0.3s]" />
            <span className="h-4 w-1 rounded-full bg-white awaaz-bar [animation-delay:0.45s]" />
            <span className="h-6 w-1 rounded-full bg-white awaaz-bar [animation-delay:0.2s]" />
            <span className="ml-2 text-xs font-semibold uppercase tracking-[0.1em]">
              Listening
            </span>
          </div>
          {liveTranscript ? (
            <p className="text-center text-base text-white/95">&ldquo;{liveTranscript}&rdquo;</p>
          ) : (
            <p className="text-sm text-white/75">Speak calmly — pauses are welcome.</p>
          )}
        </div>
      )}

      {errorMessage && (
        <div
          role="alert"
          className="rounded-[12px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-3.5 text-awaaz-text font-semibold"
        >
          {errorMessage}
        </div>
      )}

      {(needsReview || (sttResult && !sttResult.transcript && sttResult.confirmation_reason)) && (
        <div
          role="region"
          aria-label="Confirm spoken transcript"
          className="space-y-3 rounded-[14px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-4 text-awaaz-text"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-bold">
              {sttResult?.confirmation_reason ||
                "Please review your cleaned transcript before sending:"}
            </p>
            {sttResult?.provider && (
              <span className="inline-flex items-center gap-1 rounded-full border border-awaaz-border bg-awaaz-sand px-2.5 py-0.5 text-xs font-semibold">
                <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                {sttResult.provider}
              </span>
            )}
          </div>

          {sttResult?.raw_transcript && sttResult.raw_transcript !== sttResult.transcript && (
            <div className="grid gap-2 rounded-[10px] border border-awaaz-border bg-awaaz-sand p-3 text-sm md:grid-cols-2">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.08em] text-awaaz-muted">
                  Raw Speech
                </p>
                <p className="mt-0.5">{sttResult.raw_transcript}</p>
              </div>
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.08em] text-awaaz-muted">
                  Cleaned Question
                </p>
                <p className="mt-0.5 font-semibold">{sttResult.transcript}</p>
              </div>
            </div>
          )}

          {sttResult?.uncertain_spans && sttResult.uncertain_spans.length > 0 && (
            <p className="text-sm font-semibold text-awaaz-warning">
              Numbers/dates to verify:{" "}
              {sttResult.uncertain_spans.map((u) => u.text).join(", ")}
            </p>
          )}

          <label htmlFor="confirm-transcript-input" className="block text-sm font-bold">
            Edit or confirm your question:
          </label>
          <input
            id="confirm-transcript-input"
            type="text"
            value={editableTranscript}
            onChange={(e) => setEditableTranscript(e.target.value)}
            className="w-full min-h-[48px] rounded-[10px] border-[1.5px] border-awaaz-border bg-white px-3 py-2 text-[#141414]"
            placeholder="Type or correct your question here"
          />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void handleConfirmTranscript()}
              disabled={!editableTranscript.trim()}
              className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-5 py-2 font-bold text-awaaz-primaryText disabled:opacity-50"
            >
              <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
              <span>Confirm &amp; Ask</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setNeedsReview(false);
                resetVoiceState();
              }}
              className="min-h-[46px] rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand px-4 py-2 font-bold text-awaaz-text"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </section>
  );
}

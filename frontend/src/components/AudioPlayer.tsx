"use client";

import React, { useState } from "react";
import { Pause, Play, RotateCcw, Volume2 } from "lucide-react";
import { useAccessibility } from "@/hooks/useAccessibility";
import { useAudioPlayback } from "@/hooks/useAudioPlayback";
import { UI_COPY } from "@/lib/i18n";
import type { SupportedLanguage } from "@/types";

interface AudioPlayerProps {
  text: string;
  language: SupportedLanguage;
  label?: string;
}

export function AudioPlayer({ text, language, label }: AudioPlayerProps) {
  const { language: uiLang } = useAccessibility();
  const t = UI_COPY[uiLang].understand;
  const { isPlaying, isPaused, playbackMode, error, speak, togglePause, replay } =
    useAudioPlayback();
  const [rate, setRate] = useState(0.95);

  return (
    <div className="flex flex-wrap items-center gap-2 rounded-[14px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-3">
      <button
        type="button"
        onClick={() => void speak(text, language, rate)}
        className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-4 py-2 font-bold text-awaaz-primaryText hover:opacity-90"
      >
        <Volume2 className="h-5 w-5" aria-hidden="true" />
        <span>{label || t.listenBtn}</span>
      </button>

      {(isPlaying || isPaused) && (
        <button
          type="button"
          onClick={togglePause}
          className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-4 py-2 font-bold text-awaaz-text"
        >
          {isPaused ? (
            <>
              <Play className="h-5 w-5" aria-hidden="true" />
              <span>{t.resumeBtn}</span>
            </>
          ) : (
            <>
              <Pause className="h-5 w-5" aria-hidden="true" />
              <span>{t.pauseBtn}</span>
            </>
          )}
        </button>
      )}

      <button
        type="button"
        onClick={replay}
        aria-label={t.replayBtn}
        className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-4 py-2 font-bold text-awaaz-text"
      >
        <RotateCcw className="h-5 w-5" aria-hidden="true" />
        <span>{t.replayBtn}</span>
      </button>

      <div className="flex items-center gap-2 pl-2">
        <label htmlFor="speech-speed" className="text-sm font-semibold text-awaaz-muted">
          {t.speedLabel}
        </label>
        <select
          id="speech-speed"
          value={rate}
          onChange={(e) => setRate(Number(e.target.value))}
          className="min-h-[38px] rounded-[8px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-2 font-semibold text-awaaz-text"
        >
          <option value={0.8}>{t.speedSlow}</option>
          <option value={0.95}>{t.speedNormal}</option>
          <option value={1.15}>{t.speedFast}</option>
        </select>
      </div>

      {playbackMode === "live_audio" && (
        <span className="text-xs font-semibold text-awaaz-muted">{t.liveAudioBadge}</span>
      )}
      {playbackMode === "browser_fallback" && (
        <span className="text-xs font-semibold text-awaaz-muted">{t.browserVoiceBadge}</span>
      )}
      {error && (
        <p role="alert" className="text-sm font-semibold text-awaaz-warning">
          {error}
        </p>
      )}
    </div>
  );
}

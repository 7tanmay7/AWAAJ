"use client";

import React, { useState } from "react";
import { Pause, Play, RotateCcw, Volume2 } from "lucide-react";
import { useAudioPlayback } from "@/hooks/useAudioPlayback";
import type { SupportedLanguage } from "@/types";

interface AudioPlayerProps {
  text: string;
  language: SupportedLanguage;
  label?: string;
}

export function AudioPlayer({ text, language, label = "Listen to explanation" }: AudioPlayerProps) {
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
        <span>{label}</span>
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
              <span>Resume</span>
            </>
          ) : (
            <>
              <Pause className="h-5 w-5" aria-hidden="true" />
              <span>Pause</span>
            </>
          )}
        </button>
      )}

      <button
        type="button"
        onClick={replay}
        aria-label="Replay explanation audio"
        className="flex min-h-[46px] items-center gap-2 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-4 py-2 font-bold text-awaaz-text"
      >
        <RotateCcw className="h-5 w-5" aria-hidden="true" />
        <span>Replay</span>
      </button>

      <div className="flex items-center gap-2 pl-2">
        <label htmlFor="speech-speed" className="text-sm font-semibold text-awaaz-muted">
          Speed:
        </label>
        <select
          id="speech-speed"
          value={rate}
          onChange={(e) => setRate(Number(e.target.value))}
          className="min-h-[38px] rounded-[8px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-2 font-semibold text-awaaz-text"
        >
          <option value={0.8}>Slow</option>
          <option value={0.95}>Normal</option>
          <option value={1.15}>Fast</option>
        </select>
      </div>

      {playbackMode === "live_audio" && (
        <span className="text-xs font-semibold text-awaaz-muted">Gemini Voice Audio</span>
      )}
      {playbackMode === "browser_fallback" && (
        <span className="text-xs font-semibold text-awaaz-muted">
          Browser voice synthesis active
        </span>
      )}
      {error && (
        <p role="alert" className="text-sm font-semibold text-awaaz-warning">
          {error}
        </p>
      )}
    </div>
  );
}

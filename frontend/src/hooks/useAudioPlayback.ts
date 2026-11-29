"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { awaazApi } from "@/services/api";
import type { SupportedLanguage } from "@/types";

export function useAudioPlayback() {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [playbackMode, setPlaybackMode] = useState<"idle" | "live_audio" | "browser_fallback">("idle");
  const [error, setError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const lastPayloadRef = useRef<{ text: string; lang: SupportedLanguage; rate: number } | null>(null);

  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setIsPlaying(false);
    setIsPaused(false);
  }, []);

  useEffect(() => stop, [stop]);

  const speak = useCallback(
    async (text: string, language: SupportedLanguage, rate = 0.95) => {
      stop();
      setError(null);
      lastPayloadRef.current = { text, lang: language, rate };

      try {
        const res = await awaazApi.textToSpeech(text, language, rate);
        if (!res.use_browser_speech_fallback && res.audio_base64) {
          const audio = new Audio(`data:${res.mime_type};base64,${res.audio_base64}`);
          audioRef.current = audio;
          setPlaybackMode("live_audio");
          audio.onended = () => {
            setIsPlaying(false);
            setIsPaused(false);
          };
          audio.onerror = () => {
            setError("Audio playback failed.");
            setIsPlaying(false);
          };
          await audio.play();
          setIsPlaying(true);
          return;
        }
      } catch {
        // Fall through to browser Web Speech synthesis
      }

      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        setPlaybackMode("browser_fallback");
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = language === "hi" ? "hi-IN" : "en-IN";
        utter.rate = rate;
        utter.onend = () => {
          setIsPlaying(false);
          setIsPaused(false);
        };
        utter.onerror = () => {
          setIsPlaying(false);
          setIsPaused(false);
        };
        window.speechSynthesis.speak(utter);
        setIsPlaying(true);
      } else {
        setError("Voice playback is unavailable in this browser.");
      }
    },
    [stop]
  );

  const togglePause = useCallback(() => {
    if (audioRef.current) {
      if (isPaused) {
        audioRef.current.play().catch(() => undefined);
        setIsPaused(false);
        setIsPlaying(true);
      } else {
        audioRef.current.pause();
        setIsPaused(true);
        setIsPlaying(false);
      }
      return;
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      if (isPaused) {
        window.speechSynthesis.resume();
        setIsPaused(false);
        setIsPlaying(true);
      } else {
        window.speechSynthesis.pause();
        setIsPaused(true);
        setIsPlaying(false);
      }
    }
  }, [isPaused]);

  const replay = useCallback(() => {
    if (lastPayloadRef.current) {
      const { text, lang, rate } = lastPayloadRef.current;
      void speak(text, lang, rate);
    }
  }, [speak]);

  return {
    isPlaying,
    isPaused,
    playbackMode,
    error,
    speak,
    togglePause,
    replay,
    stop,
  };
}

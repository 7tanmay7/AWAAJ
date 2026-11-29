"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { awaazApi } from "@/services/api";
import type { STTResponse, SupportedLanguage } from "@/types";

export type MicStatus = "idle" | "listening" | "processing" | "error" | "denied";

interface SpeechRecognitionInstance {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((ev: { results: ArrayLike<ArrayLike<{ transcript: string; confidence: number }>> }) => void) | null;
  onerror: ((ev: { error: string }) => void) | null;
  start: () => void;
  stop: () => void;
}

function encodeWavFromFloat32(samples: Float32Array, sampleRate: number): Blob {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const writeStr = (offset: number, str: string) => {
    for (let i = 0; i < str.length; i += 1) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };
  writeStr(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, samples.length * 2, true);
  let offset = 44;
  for (let i = 0; i < samples.length; i += 1) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    offset += 2;
  }
  return new Blob([buffer], { type: "audio/wav" });
}

export function useMicrophone(language: SupportedLanguage) {
  const [status, setStatus] = useState<MicStatus>("idle");
  const [liveTranscript, setLiveTranscript] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [sttResult, setSttResult] = useState<STTResponse | null>(null);

  const streamRef = useRef<MediaStream | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const chunksRef = useRef<Float32Array[]>([]);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const liveTranscriptRef = useRef("");

  const cleanupMedia = useCallback(() => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // ignore
      }
      recognitionRef.current = null;
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => undefined);
      audioCtxRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
  }, []);

  useEffect(() => cleanupMedia, [cleanupMedia]);

  const startRecording = useCallback(async () => {
    setErrorMessage(null);
    setSttResult(null);
    setLiveTranscript("");
    liveTranscriptRef.current = "";
    chunksRef.current = [];

    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setStatus("error");
      setErrorMessage("Microphone recording is not supported in this browser. Please type your question.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const audioCtx = new AudioContext({ sampleRate: 16000 });
      audioCtxRef.current = audioCtx;
      const source = audioCtx.createMediaStreamSource(stream);
      const processor = audioCtx.createScriptProcessor(4096, 1, 1);
      processor.onaudioprocess = (e) => {
        const input = e.inputBuffer.getChannelData(0);
        chunksRef.current.push(new Float32Array(input));
      };
      source.connect(processor);
      processor.connect(audioCtx.destination);

      const SpeechRec =
        (window as unknown as Record<string, new () => SpeechRecognitionInstance>).SpeechRecognition ||
        (window as unknown as Record<string, new () => SpeechRecognitionInstance>).webkitSpeechRecognition;

      if (SpeechRec) {
        const rec = new SpeechRec();
        rec.lang = language === "hi" ? "hi-IN" : "en-IN";
        rec.continuous = true;
        rec.interimResults = true;
        rec.onresult = (event) => {
          let combined = "";
          for (let i = 0; i < event.results.length; i += 1) {
            combined += `${event.results[i][0]?.transcript || ""} `;
          }
          const trimmed = combined.trim();
          liveTranscriptRef.current = trimmed;
          setLiveTranscript(trimmed);
        };
        rec.onerror = () => {
          // Non-fatal: WAV upload still goes to backend STT
        };
        try {
          rec.start();
          recognitionRef.current = rec;
        } catch {
          // ignore
        }
      }

      setStatus("listening");
    } catch (err) {
      cleanupMedia();
      const name = err instanceof DOMException ? err.name : "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setStatus("denied");
        setErrorMessage(
          "Microphone permission was denied. You can allow microphone access in your browser or type your question below."
        );
      } else {
        setStatus("error");
        setErrorMessage("Could not access microphone. Please type your question below.");
      }
    }
  }, [cleanupMedia, language]);

  const stopRecording = useCallback(async (): Promise<STTResponse | null> => {
    setStatus("processing");
    const sampleRate = audioCtxRef.current?.sampleRate || 16000;
    const totalLen = chunksRef.current.reduce((acc, c) => acc + c.length, 0);
    const merged = new Float32Array(totalLen);
    let pos = 0;
    for (const c of chunksRef.current) {
      merged.set(c, pos);
      pos += c.length;
    }
    cleanupMedia();

    const wavBlob = encodeWavFromFloat32(merged, sampleRate);
    try {
      const res = await awaazApi.speechToText(
        wavBlob,
        language,
        liveTranscriptRef.current || undefined
      );
      setSttResult(res);
      setStatus("idle");
      return res;
    } catch (err) {
      setStatus("error");
      setErrorMessage(err instanceof Error ? err.message : "Voice transcription failed. Please type instead.");
      return null;
    }
  }, [cleanupMedia, language]);

  const resetVoiceState = useCallback(() => {
    setSttResult(null);
    setErrorMessage(null);
    setLiveTranscript("");
    setStatus("idle");
  }, []);

  return {
    status,
    liveTranscript,
    errorMessage,
    sttResult,
    startRecording,
    stopRecording,
    resetVoiceState,
  };
}

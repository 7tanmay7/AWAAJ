"use client";

import React from "react";
import { Contrast, Globe, Type } from "lucide-react";
import { useAccessibility } from "@/hooks/useAccessibility";
import { UI_COPY } from "@/lib/i18n";
import type { FontScale, SupportedLanguage } from "@/types";

const LANG_OPTIONS: { value: SupportedLanguage; label: string }[] = [
  { value: "en", label: "English" },
  { value: "hi", label: "हिन्दी" },
  { value: "hinglish", label: "Hinglish" },
];

const SCALE_OPTIONS: { value: FontScale; label: string }[] = [
  { value: "normal", label: "A" },
  { value: "large", label: "A+" },
  { value: "xlarge", label: "A++" },
];

export function AccessibilityBar() {
  const {
    language,
    setLanguage,
    highContrast,
    setHighContrast,
    fontScale,
    setFontScale,
    announce,
  } = useAccessibility();

  return (
    <div
      role="region"
      aria-label="Accessibility controls"
      className="flex flex-wrap items-center gap-2"
    >
      <div className="flex items-center gap-1.5 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand px-2.5 py-1">
        <Globe className="h-4 w-4 shrink-0 text-awaaz-text" aria-hidden="true" />
        <label htmlFor="awaaz-lang-select" className="sr-only">
          Select language
        </label>
        <select
          id="awaaz-lang-select"
          value={language}
          onChange={(e) => {
            const val = e.target.value as SupportedLanguage;
            const opt = LANG_OPTIONS.find((l) => l.value === val);
            setLanguage(val);
            announce(UI_COPY[val].a11y.languageChanged(opt?.label || val));
          }}
          className="min-h-[38px] bg-transparent pr-1 text-sm font-semibold text-awaaz-text"
        >
          {LANG_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value} className="bg-white text-slate-900">
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      <div
        className="flex items-center gap-0.5 rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-0.5"
        role="group"
        aria-label="Text size"
      >
        <Type className="ml-1.5 mr-0.5 h-4 w-4 shrink-0 text-awaaz-text" aria-hidden="true" />
        {SCALE_OPTIONS.map((opt) => {
          const active = fontScale === opt.value;
          return (
            <button
              key={opt.value}
              type="button"
              aria-pressed={active}
              onClick={() => {
                setFontScale(opt.value);
                announce(`Text size set to ${opt.value}`);
              }}
              className={`min-h-[38px] min-w-[38px] rounded-[8px] px-2 text-sm font-bold transition ${
                active
                  ? "bg-white text-[#141414] shadow-sm"
                  : "text-awaaz-text hover:bg-white/60"
              }`}
            >
              {opt.label}
            </button>
          );
        })}
      </div>

      <button
        type="button"
        aria-pressed={highContrast}
        onClick={() => {
          const next = !highContrast;
          setHighContrast(next);
          announce(next ? "High contrast mode enabled" : "High contrast mode disabled");
        }}
        className={`flex min-h-[42px] items-center gap-1.5 rounded-[10px] border-[1.5px] border-awaaz-border px-3 text-sm font-semibold transition ${
          highContrast
            ? "bg-awaaz-primary text-awaaz-primaryText"
            : "bg-awaaz-sand text-awaaz-text hover:bg-white"
        }`}
      >
        <Contrast className="h-4 w-4" aria-hidden="true" />
        <span>High Contrast</span>
      </button>
    </div>
  );
}

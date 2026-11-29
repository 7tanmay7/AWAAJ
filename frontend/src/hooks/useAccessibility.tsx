"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import type { FontScale, SupportedLanguage } from "@/types";

interface AccessibilityContextValue {
  language: SupportedLanguage;
  setLanguage: (lang: SupportedLanguage) => void;
  highContrast: boolean;
  setHighContrast: (v: boolean) => void;
  fontScale: FontScale;
  setFontScale: (s: FontScale) => void;
  announcement: string;
  announce: (msg: string) => void;
}

const AccessibilityContext = createContext<AccessibilityContextValue | null>(null);

export function AccessibilityProvider({ children }: { children: React.ReactNode }) {
  const [language, setLanguageState] = useState<SupportedLanguage>("en");
  const [highContrast, setHighContrastState] = useState(false);
  const [fontScale, setFontScaleState] = useState<FontScale>("large");
  const [announcement, setAnnouncement] = useState("");

  React.useEffect(() => {
    document.documentElement.lang = language === "hi" ? "hi" : "en";
  }, [language]);

  useEffect(() => {
    const savedLang = window.localStorage.getItem("awaaz_lang") as SupportedLanguage | null;
    const savedHc = window.localStorage.getItem("awaaz_hc");
    const savedScale = window.localStorage.getItem("awaaz_scale") as FontScale | null;
    if (savedLang === "en" || savedLang === "hi" || savedLang === "hinglish") {
      setLanguageState(savedLang);
    }
    if (savedHc === "true") {
      setHighContrastState(true);
    }
    if (savedScale === "normal" || savedScale === "large" || savedScale === "xlarge") {
      setFontScaleState(savedScale);
    }
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.contrast = highContrast ? "high" : "standard";
    root.dataset.fontScale = fontScale;
  }, [highContrast, fontScale]);

  const setLanguage = (lang: SupportedLanguage) => {
    setLanguageState(lang);
    window.localStorage.setItem("awaaz_lang", lang);
  };

  const setHighContrast = (v: boolean) => {
    setHighContrastState(v);
    window.localStorage.setItem("awaaz_hc", String(v));
  };

  const setFontScale = (s: FontScale) => {
    setFontScaleState(s);
    window.localStorage.setItem("awaaz_scale", s);
  };

  const announce = (msg: string) => {
    setAnnouncement("");
    requestAnimationFrame(() => setAnnouncement(msg));
  };

  return (
    <AccessibilityContext.Provider
      value={{
        language,
        setLanguage,
        highContrast,
        setHighContrast,
        fontScale,
        setFontScale,
        announcement,
        announce,
      }}
    >
      {children}
      <div className="sr-only" aria-live="polite" aria-atomic="true">
        {announcement}
      </div>
    </AccessibilityContext.Provider>
  );
}

export function useAccessibility() {
  const ctx = useContext(AccessibilityContext);
  if (!ctx) {
    throw new Error("useAccessibility must be used inside AccessibilityProvider");
  }
  return ctx;
}

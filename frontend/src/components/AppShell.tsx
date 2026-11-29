"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { AccessibilityBar } from "@/components/AccessibilityBar";
import { useAccessibility } from "@/hooks/useAccessibility";
import { UI_COPY } from "@/lib/i18n";

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { language } = useAccessibility();
  const t = UI_COPY[language].nav;
  const isHome = pathname === "/";
  const isDocs = pathname.startsWith("/documents");
  const isUnderstand = pathname.startsWith("/understand");

  return (
    <div className="min-h-screen flex flex-col bg-awaaz-bg text-awaaz-text">
      <header className="bg-awaaz-forest px-4 pt-4 pb-4">
        <div className="mx-auto max-w-6xl rounded-[14px] border-[1.5px] border-awaaz-border bg-awaaz-surface px-4 py-3 shadow-sm">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex flex-wrap items-center gap-4">
              <Link href="/" className="flex items-center gap-2.5">
                <span
                  aria-hidden="true"
                  className="flex h-10 items-center gap-0.5 rounded-[10px] border-[1.5px] border-awaaz-border bg-[#111111] px-2.5"
                >
                  <span className="h-3 w-0.5 rounded-full bg-white" />
                  <span className="h-5 w-0.5 rounded-full bg-white" />
                  <span className="h-4 w-0.5 rounded-full bg-white" />
                  <span className="h-6 w-0.5 rounded-full bg-white" />
                  <span className="h-3.5 w-0.5 rounded-full bg-white" />
                </span>
                <div>
                  <span className="font-serif text-2xl tracking-[-0.02em] leading-none text-awaaz-text">
                    AWAAZ
                  </span>
                  <span className="ml-2 hidden text-[11px] font-semibold uppercase tracking-[0.1em] text-awaaz-muted sm:inline">
                    {t.brandSubtitle}
                  </span>
                </div>
              </Link>

              <nav
                aria-label="Main navigation"
                className="flex items-center rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-0.5"
              >
                <Link
                  href="/"
                  aria-current={isHome ? "page" : undefined}
                  className={`min-h-[40px] flex items-center rounded-[8px] px-3.5 text-sm font-semibold transition ${isHome
                    ? "bg-white text-[#141414] shadow-sm"
                    : "text-awaaz-text hover:bg-white/60"
                    }`}
                >
                  {t.home}
                </Link>
                <Link
                  href="/documents"
                  aria-current={isDocs ? "page" : undefined}
                  className={`min-h-[40px] flex items-center rounded-[8px] px-3.5 text-sm font-semibold transition ${isDocs
                    ? "bg-white text-[#141414] shadow-sm"
                    : "text-awaaz-text hover:bg-white/60"
                    }`}
                >
                  {t.documents}
                </Link>
                <Link
                  href="/understand"
                  aria-current={isUnderstand ? "page" : undefined}
                  className={`min-h-[40px] flex items-center rounded-[8px] px-3.5 text-sm font-semibold transition ${isUnderstand
                    ? "bg-white text-[#141414] shadow-sm"
                    : "text-awaaz-text hover:bg-white/60"
                    }`}
                >
                  {t.understand}
                </Link>
              </nav>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <AccessibilityBar />
              <Link
                href="/understand"
                className="flex min-h-[42px] items-center justify-center rounded-[10px] border-[1.5px] border-awaaz-border bg-awaaz-primary px-4 py-1.5 text-sm font-bold text-awaaz-primaryText transition hover:opacity-90"
              >
                {t.startSpeaking}
              </Link>
            </div>
          </div>
        </div>
      </header>

      <main id="main-content" className="flex-1">
        {children}
      </main>
    </div>
  );
}

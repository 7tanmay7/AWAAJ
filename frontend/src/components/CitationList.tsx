"use client";

import React, { useState } from "react";
import { BookOpen, ChevronDown, ChevronUp, ShieldCheck } from "lucide-react";
import { useAccessibility } from "@/hooks/useAccessibility";
import { UI_COPY } from "@/lib/i18n";
import type { CitationItem } from "@/types";

export function CitationList({ citations }: { citations: CitationItem[] }) {
  const { language } = useAccessibility();
  const t = UI_COPY[language].understand;
  const docT = UI_COPY[language].documents;
  const [expanded, setExpanded] = useState(false);

  if (!citations.length) {
    return null;
  }

  return (
    <div className="mt-3 rounded-[14px] border-[1.5px] border-awaaz-border bg-awaaz-sand p-3.5">
      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded((v) => !v)}
        className="flex min-h-[42px] w-full items-center justify-between gap-2 text-left font-bold text-awaaz-text"
      >
        <span className="flex items-center gap-2">
          <BookOpen className="h-5 w-5" aria-hidden="true" />
          <span>
            {t.citationsTitle} ({citations.length})
          </span>
        </span>
        {expanded ? (
          <ChevronUp className="h-5 w-5" aria-hidden="true" />
        ) : (
          <ChevronDown className="h-5 w-5" aria-hidden="true" />
        )}
      </button>

      {expanded && (
        <ul className="mt-3 space-y-2.5">
          {citations.map((cit) => (
            <li
              key={cit.citation_id}
              className="rounded-[12px] border-[1.5px] border-awaaz-border bg-awaaz-surface p-3.5 text-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 font-bold">
                <span>
                  {cit.document_title}
                  {cit.page_number ? ` — ${docT.pageLabel} ${cit.page_number}` : ""}
                  {cit.section_title ? ` (${cit.section_title})` : ""}
                </span>
                <span
                  className={`inline-flex items-center gap-1 rounded-full border border-awaaz-border px-2.5 py-0.5 text-xs font-bold ${
                    cit.source_type === "document"
                      ? "bg-[#E9D8FD] text-[#141414]"
                      : "bg-white text-[#141414]"
                  }`}
                >
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  {cit.source_type === "document" ? t.yourDocumentTag : t.verifiedRefTag}
                </span>
              </div>
              <p className="mt-1.5 whitespace-pre-line text-awaaz-muted">{cit.excerpt}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

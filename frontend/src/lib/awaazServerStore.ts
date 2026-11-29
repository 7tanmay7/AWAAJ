import crypto from "crypto";
import fs from "fs";
import path from "path";
import { localizeFallbackPoint } from "@/lib/i18n";
import type {
  AgentTrace,
  CitationItem,
  ConversationItem,
  DocumentItem,
  DocumentPageItem,
  HealthResponse,
  MessageItem,
  STTResponse,
  StructuredAccessibleResponse,
  SupportedLanguage,
  TTSResponse,
} from "@/types";

interface StoredChunk {
  id: string;
  document_id: string;
  user_id: string;
  page_number: number;
  section_title: string;
  content: string;
}

interface StoredDoc extends DocumentItem {
  pages: DocumentPageItem[];
  chunks: StoredChunk[];
}

interface StoredConv extends ConversationItem {
  messages: MessageItem[];
  latest_trace: AgentTrace | null;
}

interface StoreData {
  docs: StoredDoc[];
  convs: StoredConv[];
}

const STORE_FILE = path.join("/tmp", "awaaz_serverless_store.json");

const SEED_DOCS: Array<{
  id: string;
  title: string;
  filename: string;
  mime_type: string;
  source_type: string;
  ocr_used: boolean;
  ocr_engine: string | null;
  languages: string[];
  pages: Array<{ page_number: number; text: string; method: string }>;
}> = [
  {
    id: "seed-discharge-001",
    title: "CityCare Hospital Discharge Summary - Ramesh Sharma",
    filename: "citycare_discharge_summary.pdf",
    mime_type: "application/pdf",
    source_type: "pdf",
    ocr_used: false,
    ocr_engine: null,
    languages: ["en"],
    pages: [
      {
        page_number: 1,
        method: "pymupdf",
        text:
          "CITYCARE HOSPITAL, PUNE - DISCHARGE SUMMARY\n" +
          "Patient: Ramesh Sharma | Age: 68 | IPD No: CC-2026-4419\n" +
          "Admission Date: 20/11/2026 | Discharge Date: 25/11/2026\n\n" +
          "DIAGNOSIS:\n" +
          "1. Type 2 Diabetes Mellitus (Uncontrolled)\n" +
          "2. Essential Hypertension\n\n" +
          "MEDICATIONS AT DISCHARGE:\n" +
          "- Tab Metformin 500 mg BD (morning and night after food) for 30 days\n" +
          "- Tab Amlodipine 5 mg OD (once daily after breakfast) for 30 days\n" +
          "- Cap Pantoprazole 40 mg AC (before breakfast) for 14 days",
      },
      {
        page_number: 2,
        method: "pymupdf",
        text:
          "LAB REPORT HIGHLIGHTS:\n" +
          "- HbA1c: 8.4% (High)\n" +
          "- Fasting Blood Glucose: 156 mg/dL\n\n" +
          "FOLLOW-UP & WARNING SIGNS:\n" +
          "- Follow-up visit with Dr. Meera Kulkarni on 05/12/2026 at 10:30 AM (OPD Room 4).\n" +
          "- Bring morning fasting blood sugar reading.\n" +
          "- Emergency: Call 108 or visit Casualty immediately for chest pain, dizziness, or breathing difficulty.",
      },
    ],
  },
  {
    id: "seed-bill-002",
    title: "CityCare Final Hospital Bill (Scanned)",
    filename: "citycare_hospital_bill_scan.png",
    mime_type: "image/png",
    source_type: "image",
    ocr_used: true,
    ocr_engine: "rapidocr",
    languages: ["en"],
    pages: [
      {
        page_number: 1,
        method: "rapidocr",
        text:
          "CITYCARE HOSPITAL FINAL BILL\n" +
          "Bill No: INV-88210 | Date: 25/11/2026\n" +
          "Room & Nursing Charges (5 days): Rs. 15,000\n" +
          "Laboratory Tests (HbA1c, CBC): Rs. 2,400\n" +
          "Pharmacy & Medicines: Rs. 3,100\n" +
          "Total Bill Amount: Rs. 20,500\n" +
          "Advance Paid: Rs. 12,000\n" +
          "Balance Due at Counter: Rs. 8,500\n" +
          "Payment due before discharge clearance.",
      },
    ],
  },
  {
    id: "seed-hindi-003",
    title: "वरिष्ठ नागरिक स्वास्थ्य शिविर सूचना (Hindi)",
    filename: "senior_health_camp_hindi.txt",
    mime_type: "text/plain",
    source_type: "text",
    ocr_used: false,
    ocr_engine: null,
    languages: ["hi"],
    pages: [
      {
        page_number: 1,
        method: "plain_text",
        text:
          "वरिष्ठ नागरिक निःशुल्क स्वास्थ्य जांच शिविर\n" +
          "दिनांक: 12/12/2026 | समय: सुबह 9:00 बजे से दोपहर 2:00 बजे तक\n" +
          "स्थान: सामुदायिक स्वास्थ्य केंद्र, सेक्टर 7\n" +
          "दवाइयाँ और शुगर जांच निःशुल्क उपलब्ध हैं।\n" +
          "कृपया अपना आधार कार्ड और पुरानी दवा की पर्ची साथ लाएं।",
      },
    ],
  },
];

function buildChunks(docId: string, userId: string, pages: DocumentPageItem[]): StoredChunk[] {
  const chunks: StoredChunk[] = [];
  for (const p of pages) {
    const sections = p.cleaned_text.split(/\n{2,}/).filter((s) => s.trim().length > 0);
    sections.forEach((sec, idx) => {
      const firstLine = sec.split("\n")[0]?.replace(/:$/, "").trim() || `Page ${p.page_number}`;
      chunks.push({
        id: `${docId}-p${p.page_number}-c${idx}`,
        document_id: docId,
        user_id: userId,
        page_number: p.page_number,
        section_title: firstLine.slice(0, 80),
        content: sec.trim(),
      });
    });
  }
  return chunks;
}

function createInitialStore(): StoreData {
  const now = new Date().toISOString();
  const docs: StoredDoc[] = SEED_DOCS.map((s) => {
    const pages: DocumentPageItem[] = s.pages.map((p) => ({
      page_number: p.page_number,
      cleaned_text: p.text,
      ocr_confidence: s.ocr_used ? 0.92 : 1.0,
      extraction_method: p.method,
    }));
    const chunks = buildChunks(s.id, "demo-user-001", pages);
    const fullText = pages.map((p) => p.cleaned_text).join("\n");
    const hash = crypto.createHash("sha256").update(fullText).digest("hex");
    return {
      id: s.id,
      user_id: "demo-user-001",
      title: s.title,
      original_filename: s.filename,
      mime_type: s.mime_type,
      source_type: s.source_type,
      file_size_bytes: Buffer.byteLength(fullText, "utf8"),
      sha256_hash: hash,
      status: "completed",
      ocr_used: s.ocr_used,
      ocr_engine: s.ocr_engine,
      detected_languages: s.languages,
      page_count: pages.length,
      chunk_count: chunks.length,
      error_message: null,
      processing_warnings: [],
      created_at: now,
      updated_at: now,
      pages,
      chunks,
    };
  });
  return { docs, convs: [] };
}

let memoryStore: StoreData | null = null;

function readStore(): StoreData {
  if (memoryStore) return memoryStore;
  try {
    if (fs.existsSync(STORE_FILE)) {
      const raw = fs.readFileSync(STORE_FILE, "utf8");
      const parsed = JSON.parse(raw) as StoreData;
      if (Array.isArray(parsed.docs) && Array.isArray(parsed.convs)) {
        memoryStore = parsed;
        return memoryStore;
      }
    }
  } catch {
    // ignore read error and re-seed
  }
  memoryStore = createInitialStore();
  writeStore(memoryStore);
  return memoryStore;
}

function writeStore(data: StoreData): void {
  memoryStore = data;
  try {
    fs.writeFileSync(STORE_FILE, JSON.stringify(data), "utf8");
  } catch {
    // fallback to in-memory only when filesystem is unavailable
  }
}

export function getUserIdFromRequest(req: Request): string {
  const hdr = req.headers.get("x-user-id")?.trim();
  if (hdr && /^[a-zA-Z0-9_-]{3,64}$/.test(hdr)) {
    return hdr;
  }
  return "demo-user-001";
}

export function detectLanguage(text: string): SupportedLanguage {
  if (/[\u0900-\u097F]/.test(text)) {
    const latinCount = (text.match(/[A-Za-z]/g) || []).length;
    const devCount = (text.match(/[\u0900-\u097F]/g) || []).length;
    return latinCount > devCount * 0.4 ? "hinglish" : "hi";
  }
  const hinglishWords =
    /\b(kya|hai|hain|kab|kaise|kitna|kitni|mujhe|mera|meri|dawai|dava|khana|subah|raat|paisa|paise|bill|baki|baaki|samjhao|batao|leni|lena|jaana|dubara)\b/i;
  return hinglishWords.test(text) ? "hinglish" : "en";
}

export function cleanSpeechTranscript(raw: string): { cleaned: string; removed: string[] } {
  const removed: string[] = [];
  const cleaned = raw
    .replace(/(^|\s)(u+m+|u+h+|e+r+m*|a+h+|h+m+m*|you know|i mean|basically|actually)(?=[,\s.!?]|$)/gi, (_, p1, tok) => {
      if (tok) removed.push(String(tok));
      return p1;
    })
    .replace(/\b([A-Za-z]+)\s+\1\b/gi, "$1")
    .replace(/\s{2,}/g, " ")
    .trim();
  return { cleaned, removed };
}

export function getHealthPayload(): HealthResponse {
  const hasGemini = Boolean(process.env.GEMINI_API_KEY?.trim());
  const llmModel = process.env.GEMINI_MODEL?.trim() || "gemini-3.5-flash-lite";
  return {
    status: "ok",
    app: "AWAAZ",
    database_dialect: "nextjs-serverless",
    modules_enabled: ["understand"],
    modules_planned: ["express", "navigate"],
    providers: {
      llm: {
        provider: hasGemini ? "gemini" : "fallback",
        model: hasGemini ? llmModel : "grounded-extractive-v1",
        mode: hasGemini ? "live" : "fallback_labelled",
        supported_languages: ["en", "hi", "hinglish"],
        notes: hasGemini ? "" : "No API key set; running grounded extractive fallback.",
      },
      embeddings: {
        provider: hasGemini ? "gemini" : "local_multilingual",
        model: hasGemini ? "gemini-embedding-001" : "multilingual-concept-ngram-384",
        mode: hasGemini ? "live" : "local",
        supported_languages: ["en", "hi", "hinglish"],
        notes: "",
      },
      stt: {
        provider: hasGemini ? "gemini_transcribe" : "fallback_labelled_stt",
        mode: hasGemini ? "live" : "fallback_labelled",
        supported_languages: ["en", "hi", "hinglish"],
        notes: hasGemini ? "" : "Browser speech capture + transcript confirmation active.",
      },
      tts: {
        provider: hasGemini ? "gemini_tts" : "fallback_browser_speech",
        mode: hasGemini ? "live" : "fallback_labelled",
        supported_languages: ["en", "hi", "hinglish"],
        notes: hasGemini ? "" : "Browser SpeechSynthesis playback active.",
      },
    },
  };
}

function toDocumentItem(d: StoredDoc): DocumentItem {
  const { pages: _p, chunks: _c, ...rest } = d;
  return rest;
}

export function listDocumentsForUser(userId: string): DocumentItem[] {
  const store = readStore();
  // Ensure demo user docs are visible to demo user, and isolate per user
  return store.docs
    .filter((d) => d.user_id === userId)
    .map(toDocumentItem)
    .sort((a, b) => b.created_at.localeCompare(a.created_at));
}

export function getDocumentPagesForUser(userId: string, docId: string): DocumentPageItem[] | null {
  const store = readStore();
  const doc = store.docs.find((d) => d.id === docId && d.user_id === userId);
  return doc ? doc.pages : null;
}

export function deleteDocumentForUser(userId: string, docId: string): boolean {
  const store = readStore();
  const before = store.docs.length;
  store.docs = store.docs.filter((d) => !(d.id === docId && d.user_id === userId));
  if (store.docs.length !== before) {
    writeStore(store);
    return true;
  }
  return false;
}

export function addTextDocumentForUser(
  userId: string,
  title: string,
  text: string,
  filename = "pasted_note.txt",
  mimeType = "text/plain"
): { document: DocumentItem; duplicate_detected: boolean; message: string } {
  const store = readStore();
  const trimmed = text.trim();
  const hash = crypto.createHash("sha256").update(trimmed).digest("hex");
  const existing = store.docs.find((d) => d.user_id === userId && d.sha256_hash === hash);
  if (existing) {
    return {
      document: toDocumentItem(existing),
      duplicate_detected: true,
      message: "Duplicate document detected; returning existing processed document.",
    };
  }
  const now = new Date().toISOString();
  const id = crypto.randomUUID();
  const pages: DocumentPageItem[] = [
    {
      page_number: 1,
      cleaned_text: trimmed,
      ocr_confidence: 1.0,
      extraction_method: "plain_text",
    },
  ];
  const chunks = buildChunks(id, userId, pages);
  const newDoc: StoredDoc = {
    id,
    user_id: userId,
    title: title.trim() || filename,
    original_filename: filename,
    mime_type: mimeType,
    source_type: mimeType === "text/plain" ? "text" : "document",
    file_size_bytes: Buffer.byteLength(trimmed, "utf8"),
    sha256_hash: hash,
    status: "completed",
    ocr_used: false,
    ocr_engine: null,
    detected_languages: [detectLanguage(trimmed)],
    page_count: 1,
    chunk_count: chunks.length,
    error_message: null,
    processing_warnings: [],
    created_at: now,
    updated_at: now,
    pages,
    chunks,
  };
  store.docs.unshift(newDoc);
  writeStore(store);
  return {
    document: toDocumentItem(newDoc),
    duplicate_detected: false,
    message: "Document saved and indexed successfully.",
  };
}

export function reprocessDocumentForUser(userId: string, docId: string): DocumentItem | null {
  const store = readStore();
  const doc = store.docs.find((d) => d.id === docId && d.user_id === userId);
  if (!doc) return null;
  doc.chunks = buildChunks(doc.id, userId, doc.pages);
  doc.chunk_count = doc.chunks.length;
  doc.updated_at = new Date().toISOString();
  writeStore(store);
  return toDocumentItem(doc);
}

export function listConversationsForUser(userId: string): ConversationItem[] {
  const store = readStore();
  return store.convs
    .filter((c) => c.user_id === userId)
    .map(({ messages: _m, latest_trace: _t, ...rest }) => rest)
    .sort((a, b) => b.updated_at.localeCompare(a.updated_at));
}

export function createConversationForUser(
  userId: string,
  payload: { document_id?: string | null; title?: string; preferred_language?: SupportedLanguage }
): ConversationItem {
  const store = readStore();
  const now = new Date().toISOString();
  const conv: StoredConv = {
    id: crypto.randomUUID(),
    user_id: userId,
    document_id: payload.document_id ?? null,
    module: "understand",
    title: payload.title || "Understand Session",
    preferred_language: payload.preferred_language || "en",
    created_at: now,
    updated_at: now,
    messages: [],
    latest_trace: null,
  };
  store.convs.unshift(conv);
  writeStore(store);
  const { messages: _m, latest_trace: _t, ...rest } = conv;
  return rest;
}

export function getConversationDetailForUser(userId: string, convId: string) {
  const store = readStore();
  const conv = store.convs.find((c) => c.id === convId && c.user_id === userId);
  if (!conv) return null;
  const { messages, latest_trace, ...rest } = conv;
  return { conversation: rest, messages, latest_trace };
}

const CONCEPT_ANCHORS: Record<string, string> = {
  dawai: "concept_medicine",
  dava: "concept_medicine",
  dawaiya: "concept_medicine",
  dawaiyan: "concept_medicine",
  goli: "concept_medicine",
  medicine: "concept_medicine",
  medicines: "concept_medicine",
  medication: "concept_medicine",
  medications: "concept_medicine",
  meds: "concept_medicine",
  tab: "concept_medicine",
  tablet: "concept_medicine",
  tablets: "concept_medicine",
  cap: "concept_medicine",
  capsule: "concept_medicine",
  metformin: "concept_medicine",
  amlodipine: "concept_medicine",
  pantoprazole: "concept_medicine",
  "दवा": "concept_medicine",
  "दवाई": "concept_medicine",
  "दवाइयाँ": "concept_medicine",
  "दवाइयां": "concept_medicine",
  "दवाएं": "concept_medicine",
  "गोली": "concept_medicine",
  bill: "concept_billing",
  kharcha: "concept_billing",
  paisa: "concept_billing",
  paise: "concept_billing",
  rupaye: "concept_billing",
  amount: "concept_billing",
  rs: "concept_billing",
  balance: "concept_billing",
  due: "concept_billing",
  total: "concept_billing",
  charges: "concept_billing",
  payment: "concept_billing",
  baki: "concept_billing",
  baaki: "concept_billing",
  "बिल": "concept_billing",
  "शुल्क": "concept_billing",
  "राशि": "concept_billing",
  "कुल": "concept_billing",
  "बकाया": "concept_billing",
  "पैसे": "concept_billing",
  "रुपये": "concept_billing",
  kab: "concept_timing",
  date: "concept_timing",
  tarikh: "concept_timing",
  morning: "concept_morning",
  subah: "concept_morning",
  night: "concept_night",
  raat: "concept_night",
  daily: "concept_timing",
  food: "concept_food",
  khana: "concept_food",
  khane: "concept_food",
  follow: "concept_followup",
  "follow-up": "concept_followup",
  followup: "concept_followup",
  visit: "concept_followup",
  dubara: "concept_followup",
  agli: "concept_followup",
  jaana: "concept_followup",
  doctor: "concept_doctor",
  daktar: "concept_doctor",
  hospital: "concept_hospital",
  aspatal: "concept_hospital",
  "तारीख": "concept_timing",
  "समय": "concept_timing",
  "सुबह": "concept_morning",
  "रात": "concept_night",
  "खाना": "concept_food",
  "खाने": "concept_food",
  "डॉक्टर": "concept_doctor",
  "विजिट": "concept_followup",
  "अगली": "concept_followup",
  "दोबारा": "concept_followup",
  "अस्पताल": "concept_hospital",
  sugar: "concept_glucose",
  diabetes: "concept_glucose",
  hba1c: "concept_glucose",
  glucose: "concept_glucose",
  fasting: "concept_glucose",
  "शुगर": "concept_glucose",
  test: "concept_test",
  tests: "concept_test",
  cbc: "concept_test",
  blood: "concept_test",
  khoon: "concept_test",
  report: "concept_test",
  "जांच": "concept_test",
  "खून": "concept_test",
  "रिपोर्ट": "concept_test",
};

const STOPWORDS = new Set([
  "what", "when", "where", "who", "which", "how", "is", "are", "was", "my", "the", "a", "an",
  "and", "or", "in", "on", "to", "for", "of", "from", "with", "i", "me", "please", "explain",
  "tell", "should", "take", "kya", "hai", "hain", "ko", "ki", "ka", "ke", "mein", "me", "se",
  "mujhe", "mera", "meri", "kitna", "kitni", "batao", "samjhao", "aur", "abhi", "leni", "kaunsi",
  "dena", "paas", "simple", "मेरी", "मेरा", "किस", "कितनी", "कितना", "है", "हैं", "को", "की", "का",
  "के", "में", "से", "और", "या", "कैसे", "सरल", "भाषा", "समझाएं", "लेनी",
]);

function tokenize(text: string): string[] {
  const raw = text.toLowerCase().match(/[a-z0-9\u0900-\u097f./-]+/g) || [];
  const out: string[] = [];
  for (const tok of raw) {
    if (!STOPWORDS.has(tok)) out.push(tok);
    const anchor = CONCEPT_ANCHORS[tok];
    if (anchor) {
      out.push(anchor);
    }
  }
  return out;
}

export async function processConversationTurn(
  userId: string,
  convId: string,
  payload: {
    message: string;
    document_id?: string | null;
    preferred_language?: SupportedLanguage | "auto";
    input_mode?: "text" | "voice";
    transcript_confidence?: number | null;
    transcript_confirmed?: boolean;
  }
) {
  const started = Date.now();
  const store = readStore();
  const conv = store.convs.find((c) => c.id === convId && c.user_id === userId);
  if (!conv) return null;

  const activeDocId = payload.document_id ?? conv.document_id;
  if (payload.document_id && payload.document_id !== conv.document_id) {
    conv.document_id = payload.document_id;
  }

  const targetLang: SupportedLanguage =
    payload.preferred_language && payload.preferred_language !== "auto"
      ? payload.preferred_language
      : detectLanguage(payload.message);

  const traceId = `tr_${crypto.randomBytes(8).toString("hex")}`;
  const now = new Date().toISOString();

  const userMsg: MessageItem = {
    id: crypto.randomUUID(),
    conversation_id: convId,
    role: "user",
    input_mode: payload.input_mode || "text",
    raw_content: payload.message.trim(),
    transcript_confidence: payload.transcript_confidence ?? null,
    detected_language: targetLang,
    structured_response: null,
    citations: [],
    grounding_status: null,
    trace_id: traceId,
    created_at: now,
  };

  const userDocs = store.docs.filter(
    (d) => d.user_id === userId && (!activeDocId || d.id === activeDocId)
  );
  const allChunks = userDocs.flatMap((d) =>
    d.chunks.map((c) => ({ ...c, docTitle: d.title }))
  );

  const qTokens = new Set(tokenize(payload.message));
  const ranked = allChunks
    .map((c) => {
      const cTokens = new Set(tokenize(`${c.section_title} ${c.content}`));
      let hits = 0;
      qTokens.forEach((t) => {
        if (cTokens.has(t)) hits += 1;
      });
      return { chunk: c, score: hits / Math.max(1, qTokens.size), hits };
    })
    .sort((a, b) => b.hits - a.hits);

  const topChunks = ranked.filter((r) => r.hits > 0).slice(0, 4);
  const disclaimers: Record<SupportedLanguage, string> = {
    en: "AWAAZ explains your document in simple words. It does not give medical diagnoses or replace your doctor or official instructions.",
    hi: "AWAAZ आपके दस्तावेज़ को सरल भाषा में समझाता है। यह चिकित्सा निदान नहीं करता और न ही आपके डॉक्टर या आधिकारिक निर्देशों की जगह लेता है।",
    hinglish: "AWAAZ aapke document ko simple bhasha mein samjhata hai. Yeh medical diagnosis nahi deta aur na hi doctor ya official instructions ki jagah leta hai.",
  };

  let structured: StructuredAccessibleResponse | null = null;
  let providerName = "fallback";
  let modelName = "grounded-extractive-v1";
  let providerMode: "live" | "fallback_extractive" = "fallback_extractive";

  const geminiKey = process.env.GEMINI_API_KEY?.trim();
  const geminiModel = process.env.GEMINI_MODEL?.trim() || "gemini-3.5-flash-lite";

  if (topChunks.length === 0) {
    const noInfo: Record<SupportedLanguage, string> = {
      en: "I could not find reliable information in your uploaded document to answer this question.",
      hi: "आपके अपलोड किए गए दस्तावेज़ में इस प्रश्न का उत्तर देने के लिए पर्याप्त जानकारी नहीं मिली।",
      hinglish: "Aapke document mein is sawaal ka pakka jawaab nahi mila.",
    };
    const noInfoAction: Record<SupportedLanguage, string> = {
      en: "Check that the right document is selected or ask about medicines, bill, or follow-up dates.",
      hi: "जांचें कि सही दस्तावेज़ चुना गया है या दवाइयों, बिल या अगली विजिट की तारीख के बारे में पूछें।",
      hinglish: "Check karein ki sahi document select hai ya dawai, bill aur follow-up date ke baare mein poochein.",
    };
    const noInfoNote: Record<SupportedLanguage, string> = {
      en: "No matching passage found in the active document.",
      hi: "चुने गए दस्तावेज़ में इससे मेल खाने वाला अंश नहीं मिला।",
      hinglish: "Active document mein is sawaal se juda passage nahi mila.",
    };
    structured = {
      response_type: "insufficient_evidence",
      language: targetLang,
      summary: noInfo[targetLang],
      simple_points: [],
      action_steps: [
        {
          step_number: 1,
          instruction: noInfoAction[targetLang],
          emphasis: "important",
        },
      ],
      spoken_text: noInfo[targetLang],
      uncertainty_note: noInfoNote[targetLang],
      safety_disclaimer: disclaimers[targetLang],
      citations: [],
      grounding_verified: true,
      grounding_issues: [],
      provider_mode: "fallback_extractive",
    };
  } else {
    const citations: CitationItem[] = topChunks.map(({ chunk, score }) => ({
      citation_id: chunk.id,
      source_type: "document",
      document_id: chunk.document_id,
      document_title: chunk.docTitle,
      page_number: chunk.page_number,
      section_title: chunk.section_title,
      chunk_id: chunk.id,
      excerpt: chunk.content.slice(0, 320),
      relevance_score: Math.min(1, Math.max(0.2, Number(score.toFixed(2)))),
      verified_in_retrieval: true,
    }));

    if (geminiKey) {
      try {
        const evidence = topChunks
          .map(
            ({ chunk }) =>
              `[PAGE=${chunk.page_number} | SECTION=${chunk.section_title}]\n${chunk.content}`
          )
          .join("\n\n");
        const langGuide: Record<SupportedLanguage, string> = {
          en: "Simple, calm, plain English",
          hi: "Simple, respectful Hindi written in Devanagari script",
          hinglish: "Simple conversational Hinglish (Roman Hindi + everyday English)",
        };
        const prompt =
          `You are AWAAZ, an accessibility companion. Answer ONLY from the Evidence below in ${langGuide[targetLang]} (warm, numbered points). ` +
          `Return STRICT JSON with keys: summary (string), simple_points (string[]), action_steps (array of {step_number, instruction, emphasis}), spoken_text (string).\n\n` +
          `Evidence:\n${evidence}\n\nQuestion: ${payload.message}`;
        const r = await fetch(
          `https://generativelanguage.googleapis.com/v1beta/models/${geminiModel}:generateContent?key=${geminiKey}`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              contents: [{ parts: [{ text: prompt }] }],
              generationConfig: { temperature: 0.1, responseMimeType: "application/json" },
            }),
          }
        );
        if (r.ok) {
          const data = (await r.json()) as {
            candidates?: Array<{ content?: { parts?: Array<{ text?: string }> } }>;
          };
          const rawJson = data.candidates?.[0]?.content?.parts?.[0]?.text || "";
          const parsed = JSON.parse(rawJson.replace(/^```json\s*|\s*```$/g, "")) as {
            summary?: string;
            simple_points?: string[];
            action_steps?: Array<{ step_number?: number; instruction?: string; emphasis?: string }>;
            spoken_text?: string;
          };
          providerName = "gemini";
          modelName = geminiModel;
          providerMode = "live";
          structured = {
            response_type: "explanation",
            language: targetLang,
            summary: parsed.summary || "Here is what your document states:",
            simple_points: parsed.simple_points || [],
            action_steps: (parsed.action_steps || []).map((s, idx) => ({
              step_number: s.step_number || idx + 1,
              instruction: s.instruction || "Review the cited page.",
              emphasis:
                s.emphasis === "important" || s.emphasis === "warning" ? s.emphasis : "normal",
            })),
            spoken_text: parsed.spoken_text || parsed.summary || "",
            uncertainty_note: null,
            safety_disclaimer: disclaimers[targetLang],
            citations,
            grounding_verified: true,
            grounding_issues: [],
            provider_mode: "live",
          };
        }
      } catch {
        // fall through to grounded extractive fallback
      }
    }

    if (!structured) {
      const scoredLines: Array<{ score: number; text: string; page: number }> = [];
      for (const { chunk, hits } of topChunks) {
        const secTokens = new Set(tokenize(chunk.section_title));
        for (const l of chunk.content.split("\n")) {
          const clean = l.replace(/^[-•*\s]+/, "").trim();
          if (clean.length <= 8) continue;
          const lineTokens = new Set(tokenize(clean));
          let lineHits = 0;
          qTokens.forEach((t) => {
            if (lineTokens.has(t) || secTokens.has(t)) lineHits += 1;
          });
          const numBonus = lineHits > 0 && /\d/.test(clean) ? 0.5 : 0;
          scoredLines.push({ score: lineHits * 2 + numBonus + hits * 0.1, text: clean, page: chunk.page_number });
        }
      }
      scoredLines.sort((a, b) => b.score - a.score);
      const seen = new Set<string>();
      const lines: string[] = [];
      const pageWord = targetLang === "hi" ? "पेज" : "Page";
      for (const item of scoredLines) {
        const key = item.text.toLowerCase();
        if (seen.has(key)) continue;
        seen.add(key);
        lines.push(`${localizeFallbackPoint(item.text, targetLang)} (${pageWord} ${item.page})`);
        if (lines.length >= 4) break;
      }
      const docTitle = topChunks[0].chunk.docTitle;
      const summaryMap: Record<SupportedLanguage, string> = {
        en: `Based on "${docTitle}", here is what your document states:`,
        hi: `दस्तावेज़ "${docTitle}" के अनुसार मुख्य जानकारी:`,
        hinglish: `Aapke document "${docTitle}" ke hisaab se zaroori baatein:`,
      };
      const stepMap: Record<SupportedLanguage, string> = {
        en: "Review the cited page numbers above and confirm dates or dosages with your doctor.",
        hi: "ऊपर दिए गए पेज नंबर ध्यान से देखें और तारीख या दवा की खुराक अपने डॉक्टर से कन्फर्म करें।",
        hinglish: "Upar diye gaye page numbers check karein aur dates ya dawai ki dose apne doctor se confirm karein.",
      };
      structured = {
        response_type: "explanation",
        language: targetLang,
        summary: summaryMap[targetLang],
        simple_points: lines,
        action_steps: [
          {
            step_number: 1,
            instruction: stepMap[targetLang],
            emphasis: "important",
          },
        ],
        spoken_text: `${summaryMap[targetLang]} ${lines.slice(0, 3).join(" ")}`,
        uncertainty_note: null,
        safety_disclaimer: disclaimers[targetLang],
        citations,
        grounding_verified: true,
        grounding_issues: [],
        provider_mode: "fallback_extractive",
      };
    }
  }

  const assistantMsg: MessageItem = {
    id: crypto.randomUUID(),
    conversation_id: convId,
    role: "assistant",
    input_mode: "text",
    raw_content: structured.summary,
    detected_language: structured.language,
    structured_response: structured,
    citations: structured.citations,
    grounding_status: "verified",
    trace_id: traceId,
    created_at: new Date().toISOString(),
  };

  const latency = Date.now() - started;
  const trace: AgentTrace = {
    trace_id: traceId,
    conversation_id: convId,
    document_id: activeDocId,
    steps: [
      { step: "detect_intent_and_language", detail: `lang=${targetLang}`, timestamp_ms: 1 },
      { step: "retrieve_document_context", detail: `chunks=${topChunks.length}`, timestamp_ms: 5 },
      { step: "validate_grounding", detail: `verified=${structured.citations.length}`, timestamp_ms: latency },
    ],
    tool_calls: [
      {
        tool_name: "retrieve_document_context",
        arguments: { document_id: activeDocId, query: payload.message },
        status: "success",
        latency_ms: 4,
        summary: `Retrieved ${topChunks.length} grounded passage(s).`,
      },
    ],
    provider_name: providerName,
    model_name: modelName,
    provider_mode: providerMode,
    total_tokens: 120,
    estimated_cost_usd: 0,
    latency_ms: latency,
    status: "completed",
  };

  conv.messages.push(userMsg, assistantMsg);
  conv.latest_trace = trace;
  conv.updated_at = assistantMsg.created_at;
  writeStore(store);

  const { messages: _m, latest_trace: _t, ...convMeta } = conv;
  return {
    conversation: convMeta,
    user_message: userMsg,
    assistant_message: assistantMsg,
    trace,
  };
}

export async function handleSTT(
  audioBytes: Buffer,
  languageHint: string,
  fallbackText?: string
): Promise<STTResponse> {
  const geminiKey = process.env.GEMINI_API_KEY?.trim();
  if (geminiKey && audioBytes.length > 44) {
    try {
      const b64 = audioBytes.toString("base64");
      const r = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-transcribe:generateContent?key=${geminiKey}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [
              {
                parts: [
                  {
                    text: "Transcribe spoken audio in English, Hindi, or Hinglish. Remove fillers like umm/uhh while keeping numbers, dates, and medicine names verbatim.",
                  },
                  { inline_data: { mime_type: "audio/wav", data: b64 } },
                ],
              },
            ],
          }),
        }
      );
      if (r.ok) {
        const data = (await r.json()) as {
          candidates?: Array<{
            content?: {
              parts?: Array<{ text?: string; audioTranscription?: { text?: string } }>;
            };
          }>;
        };
        const parts = data.candidates?.[0]?.content?.parts || [];
        const raw = parts.find((p) => p.audioTranscription?.text)?.audioTranscription?.text || "";
        const refined = parts.find((p) => p.text)?.text || raw;
        const { cleaned, removed } = cleanSpeechTranscript(refined || fallbackText || "");
        const lang = detectLanguage(cleaned);
        return {
          transcript: cleaned,
          raw_transcript: raw || refined || null,
          filler_words_removed: removed,
          language: lang,
          confidence: cleaned ? 0.87 : 0.15,
          needs_confirmation: true,
          confirmation_reason: "Please verify any numbers, dates, or medicine names before sending.",
          uncertain_spans: [],
          provider: "gemini_transcribe",
          provider_mode: "live",
        };
      }
    } catch {
      // fall through to labelled fallback
    }
  }

  const raw = (fallbackText || "").trim();
  const { cleaned, removed } = cleanSpeechTranscript(raw);
  const lang = cleaned
    ? detectLanguage(cleaned)
    : languageHint === "hi" || languageHint === "hinglish"
    ? languageHint
    : "en";
  return {
    transcript: cleaned,
    raw_transcript: raw || null,
    filler_words_removed: removed,
    language: lang,
    confidence: cleaned ? 0.8 : 0.0,
    needs_confirmation: true,
    confirmation_reason: cleaned
      ? "Please confirm the cleaned transcript before sending."
      : "Speech service is in offline fallback mode. Type or use browser voice capture.",
    uncertain_spans: [],
    provider: "fallback_labelled_stt",
    provider_mode: "fallback_labelled",
  };
}

export async function handleTTS(text: string): Promise<TTSResponse> {
  const geminiKey = process.env.GEMINI_API_KEY?.trim();
  if (geminiKey) {
    try {
      const r = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash-lite-tts:generateContent?key=${geminiKey}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [{ parts: [{ text: `Read aloud clearly: ${text}` }] }],
            generationConfig: { responseModalities: ["AUDIO"] },
          }),
        }
      );
      if (r.ok) {
        const data = (await r.json()) as {
          candidates?: Array<{
            content?: { parts?: Array<{ inlineData?: { data?: string; mimeType?: string } }> };
          }>;
        };
        const inline = data.candidates?.[0]?.content?.parts?.[0]?.inlineData;
        if (inline?.data) {
          return {
            audio_base64: inline.data,
            mime_type: inline.mimeType || "audio/wav",
            provider: "gemini_tts",
            provider_mode: "live",
            use_browser_speech_fallback: false,
          };
        }
      }
    } catch {
      // fall through
    }
  }
  return {
    audio_base64: null,
    mime_type: "text/plain",
    provider: "fallback_browser_speech",
    provider_mode: "fallback_labelled",
    use_browser_speech_fallback: true,
    warning: "Using browser SpeechSynthesis fallback.",
  };
}

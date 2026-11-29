import type {
  ChatTurnResponse,
  ConversationDetailResponse,
  ConversationItem,
  DocumentItem,
  DocumentPageItem,
  DocumentUploadResponse,
  HealthResponse,
  STTResponse,
  SupportedLanguage,
  TTSResponse,
} from "@/types";

function resolveApiBase(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (configured) {
    return configured.replace(/\/+$/, "");
  }
  if (process.env.NODE_ENV !== "production") {
    return "http://127.0.0.1:8000/api/v1";
  }
  throw new Error(
    "Backend API URL is not configured. Set NEXT_PUBLIC_API_BASE_URL in your production environment variables."
  );
}

function getUserIdHeader(): Record<string, string> {
  if (typeof window !== "undefined") {
    const stored = window.localStorage.getItem("awaaz_user_id");
    if (stored) {
      return { "X-User-Id": stored };
    }
  }
  return { "X-User-Id": "demo-user-001" };
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const apiBase = resolveApiBase();
  const headers = new Headers(init?.headers);
  const userHeader = getUserIdHeader();
  for (const [k, v] of Object.entries(userHeader)) {
    if (!headers.has(k)) {
      headers.set(k, v);
    }
  }
  let resp: Response;
  try {
    resp = await fetch(`${apiBase}${path}`, {
      ...init,
      headers,
    });
  } catch {
    throw new Error(
      "Unable to connect to the AWAAZ backend server. Please check your connection or verify the backend service is running."
    );
  }
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    try {
      const errBody = await resp.json();
      msg = errBody?.error?.message || errBody?.detail || msg;
    } catch {
      // ignore non-JSON error
    }
    throw new Error(msg);
  }
  if (resp.status === 204) {
    return undefined as T;
  }
  return (await resp.json()) as T;
}

export const awaazApi = {
  health: () => apiFetch<HealthResponse>("/health"),

  listDocuments: () => apiFetch<DocumentItem[]>("/documents"),

  uploadDocument: (file: File, title?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (title?.trim()) {
      form.append("title", title.trim());
    }
    return apiFetch<DocumentUploadResponse>("/documents/upload", {
      method: "POST",
      body: form,
    });
  },

  pasteDocument: (title: string, text: string, languageHint: SupportedLanguage | "auto" = "auto") =>
    apiFetch<DocumentUploadResponse>("/documents/paste", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, text, language_hint: languageHint }),
    }),

  getDocumentPages: (documentId: string) =>
    apiFetch<DocumentPageItem[]>(`/documents/${documentId}/pages`),

  reprocessDocument: (documentId: string, forceOcr = false) =>
    apiFetch<DocumentItem>(`/documents/${documentId}/reprocess`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ force_ocr: forceOcr, resume_from_checkpoint: true }),
    }),

  deleteDocument: (documentId: string) =>
    apiFetch<void>(`/documents/${documentId}`, { method: "DELETE" }),

  listConversations: () => apiFetch<ConversationItem[]>("/conversations"),

  createConversation: (payload: {
    document_id?: string | null;
    title?: string;
    preferred_language: SupportedLanguage;
  }) =>
    apiFetch<ConversationItem>("/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getConversation: (conversationId: string) =>
    apiFetch<ConversationDetailResponse>(`/conversations/${conversationId}`),

  sendMessage: (
    conversationId: string,
    payload: {
      message: string;
      document_id?: string | null;
      preferred_language: SupportedLanguage | "auto";
      input_mode: "text" | "voice";
      transcript_confidence?: number | null;
      transcript_confirmed?: boolean;
    }
  ) =>
    apiFetch<ChatTurnResponse>(`/conversations/${conversationId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  speechToText: (audioBlob: Blob, languageHint: SupportedLanguage | "auto", fallbackText?: string) => {
    const form = new FormData();
    form.append("audio", audioBlob, "recording.wav");
    form.append("language_hint", languageHint);
    if (fallbackText) {
      form.append("fallback_text", fallbackText);
    }
    return apiFetch<STTResponse>("/voice/stt", {
      method: "POST",
      body: form,
    });
  },

  textToSpeech: (text: string, language: SupportedLanguage, speakingRate = 0.95) =>
    apiFetch<TTSResponse>("/voice/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, language, speaking_rate: speakingRate }),
    }),
};

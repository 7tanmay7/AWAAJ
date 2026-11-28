export type SupportedLanguage = "en" | "hi" | "hinglish";
export type FontScale = "normal" | "large" | "xlarge";

export interface ProviderCapability {
  provider: string;
  model?: string | null;
  mode: "live" | "local" | "fallback_labelled";
  supported_languages: string[];
  notes: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  app: string;
  database_dialect: string;
  modules_enabled: string[];
  modules_planned: string[];
  providers: Record<string, ProviderCapability>;
}

export interface DocumentItem {
  id: string;
  user_id: string;
  title: string;
  original_filename: string;
  mime_type: string;
  source_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  status: "pending" | "processing" | "completed" | "failed";
  ocr_used: boolean;
  ocr_engine?: string | null;
  detected_languages: string[];
  page_count: number;
  chunk_count: number;
  error_message?: string | null;
  processing_warnings: string[];
  created_at: string;
  updated_at: string;
}

export interface DocumentUploadResponse {
  document: DocumentItem;
  duplicate_detected: boolean;
  message: string;
}

export interface DocumentPageItem {
  page_number: number;
  cleaned_text: string;
  ocr_confidence?: number | null;
  extraction_method: string;
}

export interface CitationItem {
  citation_id: string;
  source_type: "document" | "verified_knowledge";
  document_id?: string | null;
  document_title: string;
  page_number?: number | null;
  section_title: string;
  chunk_id?: string | null;
  excerpt: string;
  relevance_score: number;
  verified_in_retrieval: boolean;
}

export interface ActionStep {
  step_number: number;
  instruction: string;
  emphasis: "normal" | "important" | "warning";
}

export interface ClarificationPayload {
  needed: boolean;
  question: string;
  reason: string;
  suggested_options: string[];
}

export interface StructuredAccessibleResponse {
  response_type: "explanation" | "clarification" | "insufficient_evidence";
  language: SupportedLanguage;
  summary: string;
  simple_points: string[];
  action_steps: ActionStep[];
  spoken_text: string;
  uncertainty_note?: string | null;
  safety_disclaimer: string;
  citations: CitationItem[];
  clarification?: ClarificationPayload | null;
  grounding_verified: boolean;
  grounding_issues: string[];
  provider_mode: "live" | "fallback_extractive";
}

export interface MessageItem {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  input_mode: "text" | "voice";
  raw_content: string;
  transcript_confidence?: number | null;
  detected_language?: string | null;
  structured_response?: StructuredAccessibleResponse | null;
  citations: CitationItem[];
  grounding_status?: string | null;
  trace_id?: string | null;
  created_at: string;
}

export interface ConversationItem {
  id: string;
  user_id: string;
  document_id?: string | null;
  module: string;
  title: string;
  preferred_language: SupportedLanguage;
  created_at: string;
  updated_at: string;
}

export interface ToolCallRecord {
  tool_name: string;
  arguments: Record<string, unknown>;
  status: string;
  latency_ms: number;
  summary: string;
}

export interface AgentTrace {
  trace_id: string;
  conversation_id: string;
  document_id?: string | null;
  steps: { step: string; detail: string; timestamp_ms: number }[];
  tool_calls: ToolCallRecord[];
  provider_name: string;
  model_name: string;
  provider_mode: string;
  total_tokens: number;
  estimated_cost_usd: number;
  latency_ms: number;
  status: string;
}

export interface ChatTurnResponse {
  conversation: ConversationItem;
  user_message: MessageItem;
  assistant_message: MessageItem;
  trace: AgentTrace;
}

export interface ConversationDetailResponse {
  conversation: ConversationItem;
  messages: MessageItem[];
  latest_trace?: AgentTrace | null;
}

export interface STTResponse {
  transcript: string;
  raw_transcript?: string | null;
  filler_words_removed?: string[];
  language: SupportedLanguage;
  confidence: number;
  needs_confirmation: boolean;
  confirmation_reason?: string | null;
  uncertain_spans: { text: string; kind: string; reason: string }[];
  provider: string;
  provider_mode: "live" | "fallback_labelled";
  warning?: string | null;
}

export interface TTSResponse {
  audio_base64?: string | null;
  mime_type: string;
  provider: string;
  provider_mode: "live" | "fallback_labelled";
  use_browser_speech_fallback: boolean;
  warning?: string | null;
}

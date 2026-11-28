"use client";

import { useCallback, useEffect, useState } from "react";
import { awaazApi } from "@/services/api";
import type { AgentTrace, ConversationItem, MessageItem, SupportedLanguage } from "@/types";

export function useConversation(conversationId: string) {
  const [conversation, setConversation] = useState<ConversationItem | null>(null);
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [latestTrace, setLatestTrace] = useState<AgentTrace | null>(null);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const detail = await awaazApi.getConversation(conversationId);
      setConversation(detail.conversation);
      setMessages(detail.messages);
      setLatestTrace(detail.latest_trace || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load conversation.");
    } finally {
      setLoading(false);
    }
  }, [conversationId]);

  useEffect(() => {
    void load();
  }, [load]);

  const sendMessage = useCallback(
    async (params: {
      message: string;
      documentId?: string | null;
      preferredLanguage: SupportedLanguage | "auto";
      inputMode: "text" | "voice";
      transcriptConfidence?: number | null;
      transcriptConfirmed?: boolean;
    }) => {
      setSending(true);
      setError(null);
      try {
        const res = await awaazApi.sendMessage(conversationId, {
          message: params.message,
          document_id: params.documentId,
          preferred_language: params.preferredLanguage,
          input_mode: params.inputMode,
          transcript_confidence: params.transcriptConfidence ?? null,
          transcript_confirmed: params.transcriptConfirmed ?? true,
        });
        setConversation(res.conversation);
        setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
        setLatestTrace(res.trace);
        return res;
      } catch (err) {
        const msg = err instanceof Error ? err.message : "Failed to send message.";
        setError(msg);
        return null;
      } finally {
        setSending(false);
      }
    },
    [conversationId]
  );

  return {
    conversation,
    messages,
    latestTrace,
    loading,
    sending,
    error,
    reload: load,
    sendMessage,
  };
}

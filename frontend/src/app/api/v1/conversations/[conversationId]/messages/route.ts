import { NextResponse } from "next/server";
import { getUserIdFromRequest, processConversationTurn } from "@/lib/awaazServerStore";
import type { SupportedLanguage } from "@/types";

export async function POST(
  req: Request,
  context: { params: Promise<{ conversationId: string }> }
) {
  const userId = getUserIdFromRequest(req);
  const { conversationId } = await context.params;
  const body = (await req.json()) as {
    message?: string;
    document_id?: string | null;
    preferred_language?: SupportedLanguage | "auto";
    input_mode?: "text" | "voice";
    transcript_confidence?: number | null;
    transcript_confirmed?: boolean;
  };
  if (!body.message?.trim()) {
    return NextResponse.json({ error: { message: "Message is required." } }, { status: 422 });
  }
  const turn = await processConversationTurn(userId, conversationId, {
    message: body.message,
    document_id: body.document_id,
    preferred_language: body.preferred_language,
    input_mode: body.input_mode,
    transcript_confidence: body.transcript_confidence,
    transcript_confirmed: body.transcript_confirmed,
  });
  if (!turn) {
    return NextResponse.json({ error: { message: "Conversation not found." } }, { status: 404 });
  }
  return NextResponse.json(turn);
}

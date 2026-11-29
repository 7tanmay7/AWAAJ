import { NextResponse } from "next/server";
import {
  createConversationForUser,
  getUserIdFromRequest,
  listConversationsForUser,
} from "@/lib/awaazServerStore";
import type { SupportedLanguage } from "@/types";

export async function GET(req: Request) {
  const userId = getUserIdFromRequest(req);
  return NextResponse.json(listConversationsForUser(userId));
}

export async function POST(req: Request) {
  const userId = getUserIdFromRequest(req);
  const body = (await req.json()) as {
    document_id?: string | null;
    title?: string;
    preferred_language?: SupportedLanguage;
  };
  const conv = createConversationForUser(userId, body);
  return NextResponse.json(conv, { status: 201 });
}

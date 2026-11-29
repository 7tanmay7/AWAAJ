import { NextResponse } from "next/server";
import { getConversationDetailForUser, getUserIdFromRequest } from "@/lib/awaazServerStore";

export async function GET(
  req: Request,
  context: { params: Promise<{ conversationId: string }> }
) {
  const userId = getUserIdFromRequest(req);
  const { conversationId } = await context.params;
  const detail = getConversationDetailForUser(userId, conversationId);
  if (!detail) {
    return NextResponse.json({ error: { message: "Conversation not found." } }, { status: 404 });
  }
  return NextResponse.json(detail);
}

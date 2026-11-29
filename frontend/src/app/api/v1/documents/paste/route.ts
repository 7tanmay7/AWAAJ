import { NextResponse } from "next/server";
import { addTextDocumentForUser, getUserIdFromRequest } from "@/lib/awaazServerStore";

export async function POST(req: Request) {
  const userId = getUserIdFromRequest(req);
  const body = (await req.json()) as { title?: string; text?: string };
  if (!body.title?.trim() || !body.text || body.text.trim().length < 10) {
    return NextResponse.json(
      { error: { message: "Title and at least 10 characters of text are required." } },
      { status: 422 }
    );
  }
  const result = addTextDocumentForUser(userId, body.title, body.text);
  return NextResponse.json(result, { status: 201 });
}

import { NextResponse } from "next/server";
import { handleTTS } from "@/lib/awaazServerStore";

export async function POST(req: Request) {
  const body = (await req.json()) as { text?: string };
  if (!body.text?.trim()) {
    return NextResponse.json({ error: { message: "Text is required." } }, { status: 422 });
  }
  const result = await handleTTS(body.text);
  return NextResponse.json(result);
}

import { NextResponse } from "next/server";
import { detectLanguage } from "@/lib/awaazServerStore";

export async function POST(req: Request) {
  const body = (await req.json()) as { text?: string };
  const text = body.text || "";
  return NextResponse.json({
    language: detectLanguage(text),
    confidence: 0.9,
    script_profile: {},
  });
}

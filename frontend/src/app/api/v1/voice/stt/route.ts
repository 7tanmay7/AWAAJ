import { NextResponse } from "next/server";
import { handleSTT } from "@/lib/awaazServerStore";

export async function POST(req: Request) {
  const form = await req.formData();
  const audio = form.get("audio");
  const languageHint = String(form.get("language_hint") || "auto");
  const fallbackText = form.get("fallback_text");
  const bytes = audio instanceof File ? Buffer.from(await audio.arrayBuffer()) : Buffer.alloc(0);
  const result = await handleSTT(
    bytes,
    languageHint,
    typeof fallbackText === "string" ? fallbackText : undefined
  );
  return NextResponse.json(result);
}

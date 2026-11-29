import { NextResponse } from "next/server";
import { addTextDocumentForUser, getUserIdFromRequest } from "@/lib/awaazServerStore";

export async function POST(req: Request) {
  const userId = getUserIdFromRequest(req);
  const form = await req.formData();
  const file = form.get("file");
  const title = form.get("title");
  if (!(file instanceof File)) {
    return NextResponse.json({ error: { message: "No file uploaded." } }, { status: 422 });
  }
  const bytes = Buffer.from(await file.arrayBuffer());
  const titleStr = typeof title === "string" && title.trim() ? title.trim() : file.name;

  if (file.type === "text/plain" || file.name.toLowerCase().endsWith(".txt")) {
    const text = bytes.toString("utf8");
    const result = addTextDocumentForUser(userId, titleStr, text, file.name, "text/plain");
    return NextResponse.json(result, { status: 201 });
  }

  // Extract readable ASCII/UTF-8 text strings or use Gemini multimodal OCR if configured
  const geminiKey = process.env.GEMINI_API_KEY?.trim();
  if (geminiKey && (file.type === "application/pdf" || file.type.startsWith("image/"))) {
    try {
      const r = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=${geminiKey}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [
              {
                parts: [
                  { text: "Extract all text verbatim from this document. Preserve dates, dosages, and amounts." },
                  { inline_data: { mime_type: file.type, data: bytes.toString("base64") } },
                ],
              },
            ],
          }),
        }
      );
      if (r.ok) {
        const payload = (await r.json()) as {
          candidates?: Array<{ content?: { parts?: Array<{ text?: string }> } }>;
        };
        const extracted = payload.candidates?.[0]?.content?.parts?.[0]?.text?.trim() || "";
        if (extracted.length >= 10) {
          const result = addTextDocumentForUser(userId, titleStr, extracted, file.name, file.type);
          return NextResponse.json(result, { status: 201 });
        }
      }
    } catch {
      // fall through
    }
  }

  return NextResponse.json(
    {
      error: {
        message:
          "Binary PDF/Image extraction in serverless preview requires GEMINI_API_KEY or the Python Docker backend. You can use Paste Text or the pre-seeded sample documents right away.",
      },
    },
    { status: 422 }
  );
}

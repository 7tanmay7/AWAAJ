import { NextResponse } from "next/server";
import { getUserIdFromRequest, reprocessDocumentForUser } from "@/lib/awaazServerStore";

export async function POST(
  req: Request,
  context: { params: Promise<{ documentId: string }> }
) {
  const userId = getUserIdFromRequest(req);
  const { documentId } = await context.params;
  const doc = reprocessDocumentForUser(userId, documentId);
  if (!doc) {
    return NextResponse.json({ error: { message: "Document not found." } }, { status: 404 });
  }
  return NextResponse.json(doc);
}

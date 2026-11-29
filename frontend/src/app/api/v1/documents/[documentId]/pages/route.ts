import { NextResponse } from "next/server";
import { getDocumentPagesForUser, getUserIdFromRequest } from "@/lib/awaazServerStore";

export async function GET(
  req: Request,
  context: { params: Promise<{ documentId: string }> }
) {
  const userId = getUserIdFromRequest(req);
  const { documentId } = await context.params;
  const pages = getDocumentPagesForUser(userId, documentId);
  if (!pages) {
    return NextResponse.json({ error: { message: "Document not found." } }, { status: 404 });
  }
  return NextResponse.json(pages);
}

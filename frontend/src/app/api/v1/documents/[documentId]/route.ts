import { NextResponse } from "next/server";
import { deleteDocumentForUser, getUserIdFromRequest } from "@/lib/awaazServerStore";

export async function DELETE(
  req: Request,
  context: { params: Promise<{ documentId: string }> }
) {
  const userId = getUserIdFromRequest(req);
  const { documentId } = await context.params;
  const deleted = deleteDocumentForUser(userId, documentId);
  if (!deleted) {
    return NextResponse.json({ error: { message: "Document not found." } }, { status: 404 });
  }
  return new NextResponse(null, { status: 204 });
}

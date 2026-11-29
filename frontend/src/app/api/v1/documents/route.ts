import { NextResponse } from "next/server";
import { getUserIdFromRequest, listDocumentsForUser } from "@/lib/awaazServerStore";

export async function GET(req: Request) {
  const userId = getUserIdFromRequest(req);
  return NextResponse.json(listDocumentsForUser(userId));
}

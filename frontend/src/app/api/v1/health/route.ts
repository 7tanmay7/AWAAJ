import { NextResponse } from "next/server";
import { getHealthPayload } from "@/lib/awaazServerStore";

export async function GET() {
  return NextResponse.json(getHealthPayload());
}

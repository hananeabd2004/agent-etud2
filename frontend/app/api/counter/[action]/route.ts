import { NextResponse } from "next/server";

const FASTAPI_URL = process.env.FASTAPI_URL ?? "http://127.0.0.1:8000";
const ALLOWED = ["increment", "decrement"];

export async function POST(
  _request: Request,
  { params }: { params: Promise<{ action: string }> },
) {
  const { action } = await params;

  if (!ALLOWED.includes(action)) {
    return NextResponse.json({ error: "Action invalide." }, { status: 400 });
  }

  try {
    const res = await fetch(`${FASTAPI_URL}/counter/${action}`, {
      method: "POST",
      cache: "no-store",
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json(
      { error: "FastAPI injoignable." },
      { status: 502 },
    );
  }
}

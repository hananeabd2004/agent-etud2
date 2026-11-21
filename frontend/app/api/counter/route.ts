import { NextResponse } from "next/server";

const FASTAPI_URL = process.env.FASTAPI_URL ?? "http://127.0.0.1:8000";

// BFF : le navigateur parle à Next.js, Next.js parle à FastAPI.
export async function GET() {
  try {
    const res = await fetch(`${FASTAPI_URL}/counter`, { cache: "no-store" });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json(
      { error: "FastAPI injoignable." },
      { status: 502 },
    );
  }
}

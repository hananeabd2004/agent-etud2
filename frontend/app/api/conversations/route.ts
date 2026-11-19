
import { NextResponse } from "next/server";
import { cookies } from "next/headers";

export async function GET() {
  try {
    const cookieStore = await cookies();
    const accessToken = cookieStore.get("access_token")?.value;

    if (!accessToken) {
      return NextResponse.json(
        { error: "Session expirée. Veuillez vous reconnecter." },
        { status: 401 },
      );
    }

    const apiUrl = process.env.DJANGO_API_URL;

    if (!apiUrl) {
      return NextResponse.json(
        { error: "Configuration serveur manquante." },
        { status: 500 },
      );
    }

    const response = await fetch(`${apiUrl}/api/conversations/`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      cache: "no-store",
    });

    const data = await response.json();

    return NextResponse.json(data, {
      status: response.status,
    });
  } catch {
    return NextResponse.json(
      { error: "Impossible de récupérer les conversations." },
      { status: 500 },
    );
  }
}

export async function POST(request: Request) {
  try {
    const cookieStore = await cookies();
    const accessToken = cookieStore.get("access_token")?.value;

    if (!accessToken) {
      return NextResponse.json(
        { error: "Session expirée. Veuillez vous reconnecter." },
        { status: 401 },
      );
    }

    const body = await request.json();

    if (typeof body.title !== "string" || !body.title.trim()) {
      return NextResponse.json(
        { error: "Le titre de la conversation est obligatoire." },
        { status: 400 },
      );
    }

    const apiUrl = process.env.DJANGO_API_URL;

    if (!apiUrl) {
      return NextResponse.json(
        { error: "Configuration serveur manquante." },
        { status: 500 },
      );
    }

    const response = await fetch(`${apiUrl}/api/conversations/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({
        title: body.title.trim(),
      }),
      cache: "no-store",
    });

    const data = await response.json();

    return NextResponse.json(data, {
      status: response.status,
    });
  } catch {
    return NextResponse.json(
      { error: "Impossible de créer la conversation." },
      { status: 500 },
    );
  }
}


import { NextResponse } from "next/server";
import { cookies } from "next/headers";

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

    if (
      typeof body.question !== "string" ||
      !body.question.trim()
    ) {
      return NextResponse.json(
        { error: "Veuillez saisir une question." },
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

    const djangoResponse = await fetch(
      `${apiUrl}/api/agent/chat/`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify({
          question: body.question,
          ...(body.session_id
            ? { session_id: body.session_id }
            : {}),
        }),
        cache: "no-store",
      },
    );

    const data = await djangoResponse.json();

    return NextResponse.json(data, {
      status: djangoResponse.status,
    });
  } catch {
    return NextResponse.json(
      { error: "Impossible de contacter le serveur Django." },
      { status: 500 },
    );
  }
}

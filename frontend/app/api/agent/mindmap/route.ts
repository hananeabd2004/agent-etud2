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

    const apiUrl = process.env.DJANGO_API_URL;

    if (!apiUrl) {
      return NextResponse.json(
        { error: "Configuration serveur manquante." },
        { status: 500 },
      );
    }

    const formData = await request.formData();
    const file = formData.get("file");

    if (file instanceof File && file.size > 10 * 1024 * 1024) {
      return NextResponse.json(
        { error: "La taille maximale du fichier est de 10 Mo." },
        { status: 400 },
      );
    }

    const djangoResponse = await fetch(`${apiUrl}/api/agent/mindmap/`, {
      method: "POST",
      headers: { Authorization: `Bearer ${accessToken}` },
      body: formData,
      cache: "no-store",
    });

    const data = await djangoResponse.json();

    return NextResponse.json(data, { status: djangoResponse.status });
  } catch {
    return NextResponse.json(
      { error: "Impossible de contacter le serveur Django." },
      { status: 500 },
    );
  }
}

import { NextResponse } from "next/server";
import { cookies } from "next/headers";

// Proxy vers Django : importer un fichier (POST) ou lister ses fichiers (GET).
// Les fichiers importés sont ensuite utilisables par l'agent (lister_fichiers).

async function getAuth() {
  const cookieStore = await cookies();
  const accessToken = cookieStore.get("access_token")?.value;
  const apiUrl = process.env.DJANGO_API_URL;
  return { accessToken, apiUrl };
}

export async function GET() {
  const { accessToken, apiUrl } = await getAuth();

  if (!accessToken || !apiUrl) {
    return NextResponse.json({ error: "Non autorisé." }, { status: 401 });
  }

  const response = await fetch(`${apiUrl}/api/files/`, {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
  });

  return NextResponse.json(await response.json(), { status: response.status });
}

export async function POST(request: Request) {
  const { accessToken, apiUrl } = await getAuth();

  if (!accessToken || !apiUrl) {
    return NextResponse.json({ error: "Non autorisé." }, { status: 401 });
  }

  const formData = await request.formData();
  const file = formData.get("file");

  if (!(file instanceof File) || file.size === 0) {
    return NextResponse.json(
      { error: "Veuillez sélectionner un fichier." },
      { status: 400 },
    );
  }

  const extension = file.name.substring(file.name.lastIndexOf(".")).toLowerCase();

  if (![".pdf", ".docx", ".pptx", ".txt"].includes(extension)) {
    return NextResponse.json(
      { error: "Formats acceptés : PDF, DOCX, PPTX et TXT." },
      { status: 400 },
    );
  }

  const response = await fetch(`${apiUrl}/api/files/`, {
    method: "POST",
    headers: { Authorization: `Bearer ${accessToken}` },
    body: formData,
    cache: "no-store",
  });

  return NextResponse.json(await response.json(), { status: response.status });
}

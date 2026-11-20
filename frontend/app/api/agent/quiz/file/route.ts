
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

    const formData = await request.formData();

    const file = formData.get("file");
    const questionCount = formData.get("question_count") ?? "10";
    const questionType = formData.get("question_type") ?? "mixte";

    if (!(file instanceof File)) {
      return NextResponse.json(
        { error: "Veuillez sélectionner un fichier." },
        { status: 400 },
      );
    }

    if (file.size === 0) {
      return NextResponse.json(
        { error: "Le fichier est vide." },
        { status: 400 },
      );
    }

    if (file.size > 10 * 1024 * 1024) {
      return NextResponse.json(
        { error: "La taille maximale du fichier est de 10 Mo." },
        { status: 400 },
      );
    }

    const allowedExtensions = [".pdf", ".docx", ".pptx", ".txt"];
    const extension = file.name.substring(file.name.lastIndexOf(".")).toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      return NextResponse.json(
        { error: "Formats acceptés : PDF, DOCX, PPTX et TXT." },
        { status: 400 },
      );
    }

    const count = Number(questionCount);

    if (!Number.isInteger(count) || count < 1 || count > 30) {
      return NextResponse.json(
        { error: "Le nombre de questions doit être entre 1 et 30." },
        { status: 400 },
      );
    }

    const validTypes = ["qcm", "multiple", "vrai-faux", "mixte"];

    if (
      typeof questionType !== "string" ||
      !validTypes.includes(questionType)
    ) {
      return NextResponse.json(
        { error: "Le type de questions est invalide." },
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

    const djangoFormData = new FormData();

    djangoFormData.append("file", file, file.name);
    djangoFormData.append("question_count", String(count));
    djangoFormData.append("question_type", questionType);

    const djangoResponse = await fetch(
      `${apiUrl}/api/agent/quiz/file/`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
        body: djangoFormData,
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

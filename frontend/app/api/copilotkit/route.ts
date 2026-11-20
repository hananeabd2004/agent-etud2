
import { HttpAgent } from "@ag-ui/client";
import {
  CopilotRuntime,
  createCopilotRuntimeHandler,
} from "@copilotkit/runtime/v2";
import { cookies } from "next/headers";
import { NextResponse } from "next/server";

export async function POST(request: Request) {
  try {
    // 1. Récupérer le JWT depuis le cookie sécurisé
    const cookieStore = await cookies();
    const accessToken = cookieStore.get("access_token")?.value;

    if (!accessToken) {
      return NextResponse.json(
        { error: "Session expirée. Veuillez vous reconnecter." },
        { status: 401 },
      );
    }

    // 2. Vérifier l'adresse de Django
    const apiUrl = process.env.DJANGO_API_URL;

    if (!apiUrl) {
      return NextResponse.json(
        { error: "Configuration serveur manquante." },
        { status: 500 },
      );
    }

    // 3. Créer l'agent AG-UI distant
    const agent = new HttpAgent({
      url: `${apiUrl.replace(/\/$/, "")}/api/agent/ag-ui/`,
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    });

    // 4. Créer le Runtime CopilotKit
    const runtime = new CopilotRuntime({
      agents: {
        default: agent,
      },
    });

    // 5. Créer le gestionnaire HTTP
    const handler = createCopilotRuntimeHandler({
      runtime,
      basePath: "/api/copilotkit",
      mode: "single-route",
    });

    return await handler(request);
  } catch (error) {
    console.error("Erreur CopilotKit Runtime :", error);

    return NextResponse.json(
      { error: "Impossible de contacter l'assistant StudyMate." },
      { status: 500 },
    );
  }
}

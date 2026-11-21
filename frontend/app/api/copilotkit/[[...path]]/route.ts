
import { HttpAgent } from "@ag-ui/client";
import {
  CopilotRuntime,
  createCopilotRuntimeHandler,
} from "@copilotkit/runtime/v2";
import { NextResponse } from "next/server";

type AppUser = {
  id: string;
  name: string;
};

function getAccessToken(request: Request): string | null {
  const cookieHeader = request.headers.get("cookie");

  if (!cookieHeader) return null;

  const accessCookie = cookieHeader
    .split(";")
    .map((cookie) => cookie.trim())
    .find((cookie) => cookie.startsWith("access_token="));

  if (!accessCookie) return null;

  try {
    return decodeURIComponent(
      accessCookie.substring("access_token=".length),
    );
  } catch {
    return null;
  }
}

async function authenticateUser(
  accessToken: string,
  apiUrl: string,
): Promise<AppUser | null> {
  try {
    const response = await fetch(
      `${apiUrl.replace(/\/$/, "")}/api/me/`,
      {
        method: "GET",
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
        cache: "no-store",
      },
    );

    if (!response.ok) return null;

    const user = await response.json();

    if (
      typeof user.id !== "string" ||
      typeof user.name !== "string"
    ) {
      return null;
    }

    return {
      id: user.id,
      name: user.name,
    };
  } catch (error) {
    console.error("Erreur de vérification utilisateur :", error);
    return null;
  }
}

async function handleCopilotKitRequest(request: Request) {
  try {
    const accessToken = getAccessToken(request);
    const apiUrl = process.env.DJANGO_API_URL;

    if (!accessToken) {
      return NextResponse.json(
        { error: "Session expirée. Veuillez vous reconnecter." },
        { status: 401 },
      );
    }

    if (!apiUrl) {
      return NextResponse.json(
        { error: "Configuration Django manquante." },
        { status: 500 },
      );
    }

    const user = await authenticateUser(accessToken, apiUrl);

    if (!user) {
      return NextResponse.json(
        { error: "Utilisateur non authentifié." },
        { status: 401 },
      );
    }

    const agent = new HttpAgent({
      url: `${apiUrl.replace(/\/$/, "")}/api/agent/ag-ui/`,
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    });

    const runtime = new CopilotRuntime({
      agents: {
        default: agent,
      },
      identifyUser: async () => ({
        id: user.id,
        name: user.name,
      }),
    });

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

export async function GET(request: Request) {
  return handleCopilotKitRequest(request);
}

export async function POST(request: Request) {
  return handleCopilotKitRequest(request);
}

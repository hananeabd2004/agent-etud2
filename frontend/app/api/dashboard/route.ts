import { NextResponse } from "next/server";
import { cookies } from "next/headers";

const DJANGO_API_URL = process.env.DJANGO_API_URL;

function extractList(data: unknown): unknown[] {
  if (Array.isArray(data)) return data;
  if (
    data &&
    typeof data === "object" &&
    "results" in data &&
    Array.isArray((data as { results: unknown[] }).results)
  ) {
    return (data as { results: unknown[] }).results;
  }
  return [];
}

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

    if (!DJANGO_API_URL) {
      return NextResponse.json(
        { error: "Configuration serveur manquante." },
        { status: 500 },
      );
    }

    const baseUrl = DJANGO_API_URL.replace(/\/$/, "");
    const headers = {
      Authorization: `Bearer ${accessToken}`,
    };

    const [tasksRes, quizzesRes, mindmapsRes, conversationsRes] =
      await Promise.all([
        fetch(`${baseUrl}/api/tasks/`, { headers, cache: "no-store" }),
        fetch(`${baseUrl}/api/quizzes/`, { headers, cache: "no-store" }),
        fetch(`${baseUrl}/api/mindmaps/`, { headers, cache: "no-store" }),
        fetch(`${baseUrl}/api/conversations/`, { headers, cache: "no-store" }),
      ]);

    const [tasksData, quizzesData, mindmapsData, conversationsData] =
      await Promise.all([
        tasksRes.ok ? tasksRes.json() : [],
        quizzesRes.ok ? quizzesRes.json() : [],
        mindmapsRes.ok ? mindmapsRes.json() : [],
        conversationsRes.ok ? conversationsRes.json() : [],
      ]);

    const tasks = extractList(tasksData) as Array<{ completed?: boolean }>;
    const pendingTasksCount = tasks.filter((task) => !task.completed).length;

    return NextResponse.json({
      tasks: pendingTasksCount,
      quizzes: extractList(quizzesData).length,
      mindmaps: extractList(mindmapsData).length,
      conversations: extractList(conversationsData).length,
    });
  } catch {
    return NextResponse.json(
      { error: "Impossible de charger les statistiques du tableau de bord." },
      { status: 500 },
    );
  }
}
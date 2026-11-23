"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Sidebar from "@/components/sidebar";
import Navbar from "@/components/navbar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { History, MessageSquare, ArrowRight, Clock } from "lucide-react";

type ChatSession = {
  id: number;
  session_id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

export default function HistoryPage() {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadHistory() {
      try {
        const response = await fetch("/api/conversations", {
          cache: "no-store",
        });
        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.error || "Impossible de charger l'historique.");
        }

        const list = Array.isArray(data)
          ? data
          : Array.isArray(data.results)
            ? data.results
            : [];
        setSessions(list);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Erreur lors du chargement de l'historique.",
        );
      } finally {
        setLoading(false);
      }
    }

    loadHistory();
  }, []);

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex flex-1 flex-col">
        <Navbar />

        <main className="flex-1 space-y-6 p-8">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="rounded-xl bg-blue-100 p-3 text-blue-600">
                <History className="h-6 w-6" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-800">
                  Historique des conversations
                </h1>
                <p className="text-sm text-gray-500">
                  Retrouvez toutes vos discussions avec l&apos;assistant StudyMate.
                </p>
              </div>
            </div>

            <Link href="/chat">
              <Button>
                Nouvelle discussion
                <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </Link>
          </div>

          {error && (
            <p className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
              {error}
            </p>
          )}

          <Card>
            <CardHeader>
              <CardTitle>Mes conversations ({sessions.length})</CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <p className="py-8 text-center text-sm text-gray-500">
                  Chargement de l&apos;historique...
                </p>
              ) : sessions.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-10 text-center">
                  <Clock className="mb-3 h-8 w-8 text-gray-400" />
                  <p className="font-medium text-gray-700">
                    Aucune conversation enregistrée
                  </p>
                  <p className="mt-1 text-sm text-gray-500">
                    Démarrez une discussion dans l&apos;onglet Assistant IA.
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {sessions.map((session) => (
                    <div
                      key={session.session_id}
                      className="flex items-center justify-between rounded-lg border p-4 transition hover:bg-gray-50"
                    >
                      <div className="flex items-center gap-3">
                        <MessageSquare className="h-5 w-5 text-blue-600" />
                        <div>
                          <p className="font-medium text-gray-800">
                            {session.title}
                          </p>
                          <p className="text-xs text-gray-500">
                            Dernière activité :{" "}
                            {new Date(session.updated_at).toLocaleString("fr-FR")}
                          </p>
                        </div>
                      </div>

                      <Link href="/chat">
                        <Button variant="outline" size="sm">
                          Ouvrir le chat
                        </Button>
                      </Link>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </main>
      </div>
    </div>
  );
}
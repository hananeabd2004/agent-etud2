"use client";

import { useRouter } from "next/navigation";
import Sidebar from "@/components/sidebar";
import Navbar from "@/components/navbar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Settings, Server, ShieldCheck, LogOut } from "lucide-react";

export default function SettingsPage() {
  const router = useRouter();

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex flex-1 flex-col">
        <Navbar />

        <main className="flex-1 space-y-6 p-8">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-blue-100 p-3 text-blue-600">
              <Settings className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">Paramètres</h1>
              <p className="text-sm text-gray-500">
                Configuration de votre espace étudiant StudyMate.
              </p>
            </div>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Server className="h-5 w-5 text-blue-600" />
                  Architecture des services
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm text-gray-600">
                <p>
                  <strong>Frontend :</strong> Next.js + CopilotKit (AG-UI)
                </p>
                <p>
                  <strong>Backend principal :</strong> Django REST Framework (JWT)
                </p>
                <p>
                  <strong>Service IA :</strong> FastAPI + LangGraph + Groq
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <ShieldCheck className="h-5 w-5 text-emerald-600" />
                  Session et sécurité
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <p className="text-sm text-gray-600">
                  Votre session est sécurisée par un jeton JWT HTTP-only géré
                  par Django.
                </p>
                <Button
                  variant="outline"
                  onClick={() => router.push("/login")}
                >
                  <LogOut className="mr-2 h-4 w-4" />
                  Changer de compte / Se reconnecter
                </Button>
              </CardContent>
            </Card>
          </div>
        </main>
      </div>
    </div>
  );
}
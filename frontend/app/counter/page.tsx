
"use client";

import { useEffect, useState } from "react";
import Sidebar from "@/components/sidebar";
import Navbar from "@/components/navbar";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Minus, Plus, RefreshCw } from "lucide-react";

const API_URL = "http://127.0.0.1:8000";

export default function CounterPage() {
  const [counter, setCounter] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Récupérer la valeur initiale depuis FastAPI
  useEffect(() => {
    async function getCounter() {
      try {
        const response = await fetch(`${API_URL}/counter`);

        if (!response.ok) {
          throw new Error("Impossible de récupérer le compteur.");
        }

        const data = await response.json();
        setCounter(data.counter);
      } catch {
        setError("Impossible de contacter FastAPI.");
      } finally {
        setLoading(false);
      }
    }

    getCounter();
  }, []);

  // Incrémenter ou décrémenter le compteur
  async function updateCounter(action: "increment" | "decrement") {
    setError("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/counter/${action}`, {
        method: "POST",
      });

      if (!response.ok) {
        throw new Error("Erreur pendant la mise à jour.");
      }

      const data = await response.json();
      setCounter(data.counter);
    } catch {
      setError("Erreur de communication avec FastAPI.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex flex-1 flex-col">
        <Navbar />

        <main className="flex-1 space-y-8 p-8">
          <section>
            <h2 className="text-2xl font-bold text-gray-800">
              Test de communication API
            </h2>
            <p className="mt-2 text-gray-500">
              Compteur connecté au microservice FastAPI de StudyMate.
            </p>
          </section>

          <Card className="max-w-xl">
            <CardHeader>
              <CardTitle>Compteur FastAPI</CardTitle>
            </CardHeader>

            <CardContent className="flex flex-col items-center gap-6">
              <div className="text-6xl font-bold text-blue-600">
                {loading ? "..." : counter}
              </div>

              <div className="flex gap-4">
                <Button
                  onClick={() => updateCounter("decrement")}
                  disabled={loading}
                  variant="outline"
                >
                  <Minus className="mr-2 h-4 w-4" />
                  Diminuer
                </Button>

                <Button
                  onClick={() => updateCounter("increment")}
                  disabled={loading}
                >
                  <Plus className="mr-2 h-4 w-4" />
                  Augmenter
                </Button>
              </div>

              {error && (
                <p className="text-sm text-red-600">{error}</p>
              )}

              <p className="text-sm text-gray-500">
                Les opérations sont exécutées par le backend FastAPI.
              </p>
            </CardContent>
          </Card>
        </main>
      </div>
    </div>
  );
}

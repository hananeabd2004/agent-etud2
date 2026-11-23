
"use client";

import { useState } from "react";
import {
  Brain,
  Upload,
  FileText,
  Sparkles,
  Network,
  X,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

type MindNode = { label: string; children?: MindNode[] };

type MindMapResult = {
  id: number;
  title: string;
  content: { title?: string; root: MindNode };
};

function MindTree({ node, depth = 0 }: { node: MindNode; depth?: number }) {
  const colors = [
    "bg-purple-600 text-white",
    "bg-purple-100 text-purple-800",
    "bg-blue-50 text-blue-800",
    "bg-gray-100 text-gray-700",
    "bg-gray-50 text-gray-600",
  ];

  return (
    <li className="mt-2">
      <span
        className={`inline-block rounded-lg px-3 py-1 text-sm font-medium ${colors[Math.min(depth, colors.length - 1)]}`}
      >
        {node.label}
      </span>
      {node.children && node.children.length > 0 && (
        <ul className="ml-4 border-l-2 border-purple-200 pl-4">
          {node.children.map((child, i) => (
            <MindTree key={i} node={child} depth={depth + 1} />
          ))}
        </ul>
      )}
    </li>
  );
}

export default function MindmapsPage() {
  const [file, setFile] = useState<File | null>(null);
  const [text, setText] = useState("");
  const [levels, setLevels] = useState("3");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<MindMapResult | null>(null);

  const handleGenerate = async () => {
    if (!file && !text.trim()) {
      setMessage("Veuillez importer un fichier ou saisir un texte.");
      return;
    }

    setLoading(true);
    setMessage("");
    setResult(null);

    try {
      const formData = new FormData();
      if (file) formData.append("file", file, file.name);
      else formData.append("text", text);
      formData.append("levels", levels);

      const response = await fetch("/api/agent/mindmap", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error ?? "Erreur lors de la génération.");
        return;
      }

      setResult(data);
    } catch {
      setMessage("Impossible de contacter le serveur.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 p-6">
      <div>
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-purple-100 p-3 text-purple-700">
            <Brain size={28} />
          </div>
          <div>
            <h1 className="text-3xl font-bold">Cartes mentales</h1>
            <p className="mt-1 text-gray-500">
              Transformez vos cours en cartes mentales facilement.
            </p>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText size={20} />
              Votre contenu
            </CardTitle>
          </CardHeader>

          <CardContent className="space-y-5">
            <div>
              <label className="mb-2 block font-medium">
                Importer un fichier
              </label>

              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-gray-300 p-8 text-center hover:border-purple-500">
                <Upload size={32} className="mb-3 text-purple-600" />
                <span className="font-medium">
                  Cliquez pour choisir un fichier
                </span>
                <span className="mt-2 text-sm text-gray-500">
                  PDF, DOCX, PPTX, TXT
                </span>

                <input
                  type="file"
                  accept=".pdf,.docx,.pptx,.txt"
                  className="hidden"
                  onChange={(e) => {
                    setFile(e.target.files?.[0] || null);
                    setMessage("");
                  }}
                />
              </label>

              {file && (
                <div className="mt-3 flex items-center justify-between rounded-lg bg-purple-50 p-3">
                  <span className="truncate text-sm">{file.name}</span>
                  <button
                    onClick={() => setFile(null)}
                    className="ml-2 text-red-500"
                    aria-label="Supprimer le fichier"
                  >
                    <X size={18} />
                  </button>
                </div>
              )}
            </div>

            <div className="text-center text-sm font-medium text-gray-400">
              OU
            </div>

            <div>
              <label className="mb-2 block font-medium">
                Saisir votre texte
              </label>
              <textarea
                value={text}
                onChange={(e) => {
                  setText(e.target.value);
                  setMessage("");
                }}
                placeholder="Collez ici votre cours ou votre texte..."
                rows={7}
                className="w-full rounded-xl border border-gray-300 p-4 outline-none focus:border-purple-500"
              />
            </div>

            <div>
              <label className="mb-2 block font-medium">
                Nombre de niveaux
              </label>
              <select
                value={levels}
                onChange={(e) => setLevels(e.target.value)}
                className="w-full rounded-lg border border-gray-300 p-3"
              >
                <option value="2">2 niveaux</option>
                <option value="3">3 niveaux</option>
                <option value="4">4 niveaux</option>
                <option value="5">5 niveaux</option>
              </select>
            </div>

            <Button
              onClick={handleGenerate}
              disabled={loading}
              className="w-full bg-purple-600 hover:bg-purple-700"
            >
              <Sparkles size={18} className="mr-2" />
              {loading ? "Génération en cours..." : "Générer ma carte mentale"}
            </Button>

            {message && (
              <p className="rounded-lg bg-purple-50 p-3 text-sm text-purple-700">
                {message}
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Network size={20} />
              Aperçu de la carte mentale
            </CardTitle>
          </CardHeader>

          <CardContent className="min-h-[450px]">
            {result ? (
              <div className="space-y-3">
                <h3 className="text-xl font-semibold">{result.title}</h3>
                <ul>
                  <MindTree node={result.content.root} />
                </ul>
              </div>
            ) : (
              <div className="flex min-h-[450px] flex-col items-center justify-center text-center">
                <div className="rounded-full bg-purple-100 p-6 text-purple-600">
                  <Brain size={48} />
                </div>
                <h3 className="mt-5 text-xl font-semibold">
                  Votre carte mentale apparaîtra ici
                </h3>
                <p className="mt-2 max-w-sm text-sm text-gray-500">
                  Importez un document ou saisissez un texte, ou demandez-la
                  directement à l&apos;agent dans le chat.
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

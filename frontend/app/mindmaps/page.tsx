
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

export default function MindmapsPage() {
  const [file, setFile] = useState<File | null>(null);
  const [text, setText] = useState("");
  const [levels, setLevels] = useState("3");
  const [message, setMessage] = useState("");

  const handleGenerate = () => {
    if (!file && !text.trim()) {
      setMessage("Veuillez importer un fichier ou saisir un texte.");
      return;
    }

    setMessage(
      "Votre contenu est prêt. La connexion avec le backend IA sera ajoutée ensuite."
    );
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
                  PDF, DOCX, PPTX, TXT, PNG, JPG
                </span>

                <input
                  type="file"
                  accept=".pdf,.docx,.pptx,.txt,.png,.jpg,.jpeg"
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
              className="w-full bg-purple-600 hover:bg-purple-700"
            >
              <Sparkles size={18} className="mr-2" />
              Générer ma carte mentale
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

          <CardContent className="flex min-h-[450px] flex-col items-center justify-center text-center">
            <div className="rounded-full bg-purple-100 p-6 text-purple-600">
              <Brain size={48} />
            </div>

            <h3 className="mt-5 text-xl font-semibold">
              Votre carte mentale apparaîtra ici
            </h3>

            <p className="mt-2 max-w-sm text-sm text-gray-500">
              Importez un document ou saisissez un texte pour préparer la
              génération de votre carte mentale.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

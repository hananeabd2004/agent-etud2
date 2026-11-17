
"use client";

import { useState } from "react";
import {
  BookOpen,
  FileText,
  Upload,
  Sparkles,
  Brain,
  X,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const acceptedFormats = ".pdf,.docx,.pptx,.txt,.png,.jpg,.jpeg";

export default function QuizPage() {
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [questionCount, setQuestionCount] = useState("10");
  const [questionType, setQuestionType] = useState("mixte");
  const [message, setMessage] = useState("");

  function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const selectedFile = event.target.files?.[0];

    if (selectedFile) {
      setFile(selectedFile);
      setMessage("");
    }
  }

  function handleGenerate() {
    if (!text.trim() && !file) {
      setMessage("Veuillez saisir un cours ou importer un fichier.");
      return;
    }

    setMessage(
      "Votre contenu est prêt. La génération du quiz sera connectée au backend."
    );
  }

  return (
    <div className="space-y-8 p-6">
      <div>
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-blue-100 p-3 text-blue-700">
            <Brain size={26} />
          </div>
          <div>
            <h1 className="text-3xl font-bold">Générateur de quiz</h1>
            <p className="mt-1 text-gray-500">
              Transformez vos cours en quiz pour tester vos connaissances.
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
              <label className="mb-2 block text-sm font-medium">
                Saisir votre cours ou votre texte
              </label>
              <textarea
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Collez ici votre cours, vos notes ou le contenu à réviser..."
                className="min-h-48 w-full rounded-lg border border-gray-200 p-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </div>

            <div className="flex items-center gap-3">
              <div className="h-px flex-1 bg-gray-200" />
              <span className="text-xs text-gray-400">OU</span>
              <div className="h-px flex-1 bg-gray-200" />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">
                Importer un document
              </label>

              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-gray-300 p-7 text-center transition hover:border-blue-500 hover:bg-blue-50">
                <Upload className="mb-3 text-blue-600" size={30} />
                <span className="font-medium">
                  Cliquez pour choisir un fichier
                </span>
                <span className="mt-1 text-xs text-gray-500">
                  PDF, DOCX, PPTX, TXT, PNG, JPG, JPEG
                </span>
                <input
                  type="file"
                  accept={acceptedFormats}
                  onChange={handleFileChange}
                  className="hidden"
                />
              </label>

              {file && (
                <div className="mt-3 flex items-center justify-between rounded-lg bg-blue-50 p-3">
                  <div className="flex items-center gap-2 overflow-hidden">
                    <FileText size={20} className="shrink-0 text-blue-600" />
                    <span className="truncate text-sm">{file.name}</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setFile(null)}
                    className="text-gray-500 hover:text-red-600"
                    aria-label="Supprimer le fichier"
                  >
                    <X size={18} />
                  </button>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sparkles size={20} />
              Configuration du quiz
            </CardTitle>
          </CardHeader>

          <CardContent className="space-y-6">
            <div>
              <label className="mb-2 block text-sm font-medium">
                Nombre de questions
              </label>
              <Input
                type="number"
                min="1"
                max="30"
                value={questionCount}
                onChange={(e) => setQuestionCount(e.target.value)}
              />
              <p className="mt-1 text-xs text-gray-500">
                Choisissez entre 1 et 30 questions.
              </p>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">
                Type de questions
              </label>
              <select
                value={questionType}
                onChange={(e) => setQuestionType(e.target.value)}
                className="w-full rounded-lg border border-gray-200 bg-white p-3 text-sm outline-none focus:border-blue-500"
              >
                <option value="qcm">QCM (une seule bonne réponse)</option>
                <option value="multiple">Choix multiples</option>
                <option value="vrai-faux">Vrai ou faux</option>
                <option value="mixte">Mélange de types</option>
              </select>
            </div>

            <div className="rounded-xl bg-blue-50 p-4">
              <div className="flex items-center gap-2 font-medium text-blue-800">
                <BookOpen size={18} />
                Résumé de votre configuration
              </div>
              <p className="mt-2 text-sm text-blue-700">
                {questionCount || "0"} questions
              </p>
              <p className="text-sm text-blue-700">
                Type : {questionType}
              </p>
              <p className="text-sm text-blue-700">
                Source : {file ? file.name : text.trim() ? "Texte saisi" : "Non définie"}
              </p>
            </div>

            <Button
              onClick={handleGenerate}
              className="w-full"
              disabled={
                !questionCount ||
                Number(questionCount) < 1 ||
                Number(questionCount) > 30
              }
            >
              <Sparkles className="mr-2" size={18} />
              Générer le quiz
            </Button>

            {message && (
              <p className="rounded-lg bg-gray-100 p-3 text-sm text-gray-700">
                {message}
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}


"use client";

import { useState } from "react";

import {
  BookOpen,
  FileText,
  Upload,
  Sparkles,
  Brain,
  X,
  CheckCircle,
  XCircle,
  RotateCcw,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const acceptedFormats = ".pdf,.docx,.pptx,.txt";

type QuizQuestion = {
  question: string;
  type?: string;
  options: string[];
  correct_answer: unknown;
  explanation: string;
};

type GeneratedQuiz = {
  id?: number;
  title: string;
  content?: {
    questions?: QuizQuestion[];
  };
  questions?: QuizQuestion[];
};

type SelectedAnswers = Record<number, string[]>;

export default function QuizPage() {
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [questionCount, setQuestionCount] = useState("10");
  const [questionType, setQuestionType] = useState("mixte");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [quiz, setQuiz] = useState<GeneratedQuiz | null>(null);
  const [selectedAnswers, setSelectedAnswers] = useState<SelectedAnswers>({});
  const [submitted, setSubmitted] = useState(false);

  function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const selectedFile = event.target.files?.[0];

    if (selectedFile) {
      setFile(selectedFile);
      setMessage("");
      setQuiz(null);
      setSelectedAnswers({});
      setSubmitted(false);
    }
  }

  async function handleGenerate() {
    if (!file && !text.trim()) {
      setMessage("Veuillez saisir le contenu de votre cours ou importer un fichier.");
      return;
    }

    const count = Number(questionCount);

    if (!Number.isInteger(count) || count < 1 || count > 30) {
      setMessage("Le nombre de questions doit être compris entre 1 et 30.");
      return;
    }

    setLoading(true);
    setMessage("");
    setQuiz(null);
    setSelectedAnswers({});
    setSubmitted(false);

    try {
      let response: Response;

      if (file) {
        const formData = new FormData();

        formData.append("file", file);
        formData.append("question_count", String(count));
        formData.append("question_type", questionType);

        response = await fetch("/api/agent/quiz/file", {
          method: "POST",
          body: formData,
        });
      } else {
        response = await fetch("/api/agent/quiz", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            content: text,
            question_count: count,
            question_type: questionType,
          }),
        });
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.error || "Une erreur est survenue pendant la génération."
        );
      }

      setQuiz(data);
      setMessage("Votre quiz a été généré avec succès !");
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "Impossible de générer le quiz."
      );
    } finally {
      setLoading(false);
    }
  }

  const questions = quiz?.content?.questions ?? quiz?.questions ?? [];

  function normalizeAnswer(answer: unknown): string {
    let value = "";

    if (typeof answer === "string" || typeof answer === "number") {
      value = String(answer);
    } else if (Array.isArray(answer)) {
      value = answer.map((item) => String(item)).join(", ");
    } else if (answer && typeof answer === "object") {
      const obj = answer as Record<string, unknown>;
      const possibleAnswer =
        obj.answer ?? obj.correct_answer ?? obj.text ?? obj.option;

      if (possibleAnswer !== undefined) {
        return normalizeAnswer(possibleAnswer);
      }
    }

    return value
      .trim()
      .toLowerCase()
      .replace(/^[a-d][).:\-\s]+/i, "")
      .replace(/\s+/g, " ");
  }

  function getCorrectOptions(question: QuizQuestion): string[] {
    const rawAnswer = question.correct_answer;
    const answers = Array.isArray(rawAnswer) ? rawAnswer : [rawAnswer];

    return answers
      .map((answer) => {
        let correctAnswer = "";

        if (
          typeof answer === "string" ||
          typeof answer === "number"
        ) {
          correctAnswer = String(answer).trim();
        } else if (answer && typeof answer === "object") {
          const obj = answer as Record<string, unknown>;
          const possibleAnswer =
            obj.answer ?? obj.correct_answer ?? obj.text ?? obj.option;

          correctAnswer = normalizeAnswer(possibleAnswer);
        }

        const letterMatch = correctAnswer.match(/^([A-D])[\s).:\-]*$/i);

        if (letterMatch) {
          const index =
            letterMatch[1].toUpperCase().charCodeAt(0) - 65;

          return question.options[index] ?? correctAnswer;
        }

        const matchingOption = question.options.find(
          (option) =>
            normalizeAnswer(option) === normalizeAnswer(correctAnswer)
        );

        return matchingOption ?? correctAnswer;
      })
      .filter((answer) => answer !== "");
  }

  function isMultipleQuestion(question: QuizQuestion): boolean {
    return (
      question.type === "multiple" ||
      (Array.isArray(question.correct_answer) &&
        question.correct_answer.length > 1)
    );
  }

  function handleSelectAnswer(
    questionIndex: number,
    option: string,
    multiple: boolean
  ) {
    if (submitted) return;

    setSelectedAnswers((previous) => {
      const currentAnswers = previous[questionIndex] ?? [];

      if (multiple) {
        const updatedAnswers = currentAnswers.includes(option)
          ? currentAnswers.filter((answer) => answer !== option)
          : [...currentAnswers, option];

        return {
          ...previous,
          [questionIndex]: updatedAnswers,
        };
      }

      return {
        ...previous,
        [questionIndex]: [option],
      };
    });
  }

  function isAnswerCorrect(
    question: QuizQuestion,
    questionIndex: number
  ): boolean {
    const correctOptions = getCorrectOptions(question);
    const selected = selectedAnswers[questionIndex] ?? [];

    if (selected.length !== correctOptions.length) {
      return false;
    }

    return correctOptions.every((correctOption) =>
      selected.some(
        (selectedOption) =>
          normalizeAnswer(selectedOption) ===
          normalizeAnswer(correctOption)
      )
    );
  }

  function handleSubmitQuiz() {
    const allAnswered = questions.every(
      (_, index) => (selectedAnswers[index] ?? []).length > 0
    );

    if (!allAnswered) {
      setMessage(
        "Veuillez répondre à toutes les questions avant de terminer le quiz."
      );
      return;
    }

    setMessage("");
    setSubmitted(true);
  }

  function getScore() {
    return questions.reduce(
      (score, question, index) =>
        isAnswerCorrect(question, index) ? score + 1 : score,
      0
    );
  }

  function restartQuiz() {
    setSelectedAnswers({});
    setSubmitted(false);
    setMessage("");
  }

  function removeFile() {
    setFile(null);
    setMessage("");
  }

  return (
    <div className="space-y-8 p-6">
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
                  PDF, DOCX, PPTX, TXT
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
                    onClick={removeFile}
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
                Source :{" "}
                {file
                  ? file.name
                  : text.trim()
                    ? "Texte saisi"
                    : "Non définie"}
              </p>
            </div>

            <Button
              onClick={handleGenerate}
              className="w-full"
              disabled={loading || !questionCount}
            >
              <Sparkles className="mr-2" size={18} />
              {loading ? "Génération en cours..." : "Générer le quiz"}
            </Button>

            {message && (
              <p className="rounded-lg bg-gray-100 p-3 text-sm text-gray-700">
                {message}
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {quiz && questions.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>{quiz.title}</CardTitle>

            <p className="text-sm text-gray-500">
              Sélectionnez une réponse pour chaque question. Pour les choix
              multiples, vous pouvez sélectionner plusieurs propositions.
              La correction sera affichée lorsque vous aurez terminé.
            </p>
          </CardHeader>

          <CardContent className="space-y-6">
            {questions.map((question, index) => {
              const correctOptions = getCorrectOptions(question);
              const selected = selectedAnswers[index] ?? [];
              const multiple = isMultipleQuestion(question);
              const isCorrect = isAnswerCorrect(question, index);

              return (
                <div key={index} className="rounded-xl border p-4">
                  <h3 className="font-semibold">
                    Question {index + 1} : {question.question}
                  </h3>

                  <p className="mt-2 text-xs text-gray-500">
                    {multiple
                      ? "Plusieurs réponses possibles — cochez toutes les bonnes réponses."
                      : "Une seule réponse possible."}
                  </p>

                  <div className="mt-4 space-y-3">
                    {question.options?.map((option, optionIndex) => {
                      const isSelected = selected.includes(option);

                      const isCorrectOption = correctOptions.some(
                        (correctOption) =>
                          normalizeAnswer(option) ===
                          normalizeAnswer(correctOption)
                      );

                      let optionStyle =
                        "border-gray-200 bg-white hover:bg-blue-50 hover:border-blue-300";

                      if (!submitted && isSelected) {
                        optionStyle = "border-blue-500 bg-blue-50";
                      }

                      if (submitted && isCorrectOption) {
                        optionStyle =
                          "border-green-500 bg-green-50 text-green-800";
                      } else if (submitted && isSelected && !isCorrectOption) {
                        optionStyle =
                          "border-red-500 bg-red-50 text-red-800";
                      }

                      return (
                        <button
                          key={optionIndex}
                          type="button"
                          disabled={submitted}
                          onClick={() =>
                            handleSelectAnswer(index, option, multiple)
                          }
                          className={`flex w-full items-center justify-between gap-3 rounded-lg border p-3 text-left text-sm transition ${optionStyle} ${
                            submitted ? "cursor-default" : "cursor-pointer"
                          }`}
                        >
                          <span className="flex items-center gap-3">
                            {multiple ? (
                              <input
                                type="checkbox"
                                checked={isSelected}
                                readOnly
                                tabIndex={-1}
                                className="h-4 w-4 accent-blue-600"
                              />
                            ) : (
                              <span
                                className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${
                                  isSelected
                                    ? "border-blue-600 bg-blue-600"
                                    : "border-gray-400"
                                }`}
                              >
                                {isSelected && (
                                  <span className="h-2 w-2 rounded-full bg-white" />
                                )}
                              </span>
                            )}

                            <span>
                              <strong className="mr-2">
                                {String.fromCharCode(65 + optionIndex)}.
                              </strong>
                              {option}
                            </span>
                          </span>

                          {submitted && isCorrectOption && (
                            <CheckCircle
                              size={20}
                              className="shrink-0 text-green-600"
                            />
                          )}

                          {submitted && isSelected && !isCorrectOption && (
                            <XCircle
                              size={20}
                              className="shrink-0 text-red-600"
                            />
                          )}
                        </button>
                      );
                    })}
                  </div>

                  {submitted && (
                    <div
                      className={`mt-4 rounded-lg border p-4 ${
                        isCorrect
                          ? "border-green-200 bg-green-50"
                          : "border-red-200 bg-red-50"
                      }`}
                    >
                      <div className="flex items-center gap-2 font-semibold">
                        {isCorrect ? (
                          <>
                            <CheckCircle
                              size={20}
                              className="text-green-600"
                            />
                            <span className="text-green-800">
                              Toutes les réponses sont correctes !
                            </span>
                          </>
                        ) : (
                          <>
                            <XCircle size={20} className="text-red-600" />
                            <span className="text-red-800">
                              Réponse incorrecte ou incomplète.
                            </span>
                          </>
                        )}
                      </div>

                      <p className="mt-2 text-sm text-gray-800">
                        <strong>Vos réponses :</strong>{" "}
                        {selected.join(", ")}
                      </p>

                      <p className="mt-2 text-sm text-gray-800">
                        <strong>Bonnes réponses :</strong>{" "}
                        {correctOptions.join(", ")}
                      </p>

                      <p className="mt-3 text-sm text-gray-800">
                        <strong>Explication :</strong>{" "}
                        {question.explanation}
                      </p>
                    </div>
                  )}
                </div>
              );
            })}

            {!submitted ? (
              <div className="space-y-3">
                <p className="text-sm text-gray-500">
                  Questions répondues :{" "}
                  {
                    questions.filter(
                      (_, index) =>
                        (selectedAnswers[index] ?? []).length > 0
                    ).length
                  }{" "}
                  / {questions.length}
                </p>

                <Button
                  onClick={handleSubmitQuiz}
                  className="w-full"
                  disabled={questions.some(
                    (_, index) =>
                      (selectedAnswers[index] ?? []).length === 0
                  )}
                >
                  Terminer et corriger
                </Button>
              </div>
            ) : (
              <div className="space-y-4 rounded-xl border bg-gray-50 p-5 text-center">
                <h2 className="text-2xl font-bold">Résultat du quiz</h2>

                <p className="text-4xl font-bold text-blue-700">
                  {getScore()} / {questions.length}
                </p>

                <p className="text-gray-600">
                  {Math.round((getScore() / questions.length) * 100)} % de
                  bonnes réponses
                </p>

                <Button
                  onClick={restartQuiz}
                  variant="outline"
                  className="w-full"
                >
                  <RotateCcw className="mr-2" size={18} />
                  Recommencer le quiz
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

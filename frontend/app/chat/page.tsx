
"use client";

import { useCallback, useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";

import {
  Send,
  Bot,
  User,
  Plus,
  MessageSquare,
  RefreshCw,
} from "lucide-react";

type ChatMessage = {
  id?: number;
  role: "user" | "assistant";
  content: string;
  created_at?: string;
};

type ChatSession = {
  id: number;
  session_id: string;
  title: string;
  updated_at: string;
};

// Corrige les caractères Markdown échappés par l'agent.
function normalizeMarkdown(content: string) {
  return content.replace(/\\([*_~#>|`\-])/g, "$1");
}

export default function ChatPage() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);

  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [error, setError] = useState("");

  const loadConversations = useCallback(async () => {
    setHistoryLoading(true);

    try {
      const response = await fetch("/api/conversations", {
        method: "GET",
        cache: "no-store",
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.error || "Impossible de charger les conversations.",
        );
      }

      const conversations = Array.isArray(data)
        ? data
        : Array.isArray(data.results)
          ? data.results
          : [];

      setSessions(conversations);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Erreur lors du chargement de l'historique.",
      );
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  async function openConversation(id: string) {
    if (loading) return;

    setError("");
    setHistoryLoading(true);

    try {
      const response = await fetch(
        `/api/conversations/${encodeURIComponent(id)}/messages`,
        {
          method: "GET",
          cache: "no-store",
        },
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.error || "Impossible de récupérer les messages.",
        );
      }

      const conversationMessages = Array.isArray(data)
        ? data
        : Array.isArray(data.results)
          ? data.results
          : [];

      const validMessages = conversationMessages.filter(
        (msg: ChatMessage) =>
          msg.role === "user" || msg.role === "assistant",
      );

      setMessages(validMessages);
      setSessionId(id);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Erreur lors de l'ouverture de la conversation.",
      );
    } finally {
      setHistoryLoading(false);
    }
  }

  function createNewConversation() {
    if (loading) return;

    setSessionId(null);
    setMessages([]);
    setMessage("");
    setError("");
  }

  async function handleSend() {
    const question = message.trim();

    if (!question || loading) return;

    setMessage("");
    setError("");

    setMessages((previous) => [
      ...previous,
      { role: "user", content: question },
    ]);

    setLoading(true);

    try {
      const response = await fetch("/api/agent/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question,
          ...(sessionId ? { session_id: sessionId } : {}),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Une erreur est survenue.");
      }

      if (typeof data.answer !== "string" || !data.answer.trim()) {
        throw new Error("L'assistant n'a pas retourné de réponse.");
      }

      if (data.session_id) {
        setSessionId(data.session_id);
      }

      setMessages((previous) => [
        ...previous,
        { role: "assistant", content: data.answer },
      ]);

      await loadConversations();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Impossible de contacter l'assistant IA.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-full min-h-[600px] gap-4 p-4 md:p-6">
      {/* Historique des conversations */}
      <Card className="flex w-64 shrink-0 flex-col p-3">
        <Button
          className="mb-4 w-full"
          onClick={createNewConversation}
          disabled={loading}
        >
          <Plus className="mr-2 h-4 w-4" />
          Nouvelle conversation
        </Button>

        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-semibold">Historique</h2>

          <Button
            variant="ghost"
            size="icon"
            onClick={loadConversations}
            disabled={historyLoading}
            title="Actualiser l'historique"
          >
            <RefreshCw className="h-4 w-4" />
          </Button>
        </div>

        <div className="flex flex-1 flex-col gap-2 overflow-y-auto">
          {historyLoading && sessions.length === 0 && (
            <p className="text-sm text-muted-foreground">
              Chargement...
            </p>
          )}

          {!historyLoading && sessions.length === 0 && (
            <p className="text-sm text-muted-foreground">
              Aucune conversation pour le moment.
            </p>
          )}

          {sessions.map((session) => (
            <Button
              key={session.session_id}
              variant={
                sessionId === session.session_id ? "secondary" : "ghost"
              }
              className="h-auto w-full justify-start whitespace-normal px-3 py-3 text-left"
              onClick={() => openConversation(session.session_id)}
              disabled={loading || historyLoading}
            >
              <MessageSquare className="mr-2 h-4 w-4 shrink-0" />
              <span className="truncate">{session.title}</span>
            </Button>
          ))}
        </div>
      </Card>

      {/* Zone de discussion */}
      <div className="flex min-w-0 flex-1 flex-col gap-4">
        <div>
          <h1 className="text-2xl font-bold">Assistant IA</h1>
          <p className="text-muted-foreground">
            Pose tes questions et travaille avec ton assistant étudiant.
          </p>
        </div>

        <Card className="flex min-h-[500px] flex-1 flex-col p-4">
          <div className="flex items-center gap-3 border-b pb-4">
            <div className="rounded-full bg-primary/10 p-2">
              <Bot className="h-6 w-6 text-primary" />
            </div>

            <div>
              <h2 className="font-semibold">StudyMate Assistant</h2>
              <p className="text-sm text-muted-foreground">
                Assistant étudiant
              </p>
            </div>
          </div>

          <div className="flex flex-1 flex-col gap-4 overflow-y-auto py-4">
            {historyLoading && (
              <p className="text-center text-sm text-muted-foreground">
                Chargement de la conversation...
              </p>
            )}

            {!historyLoading && messages.length === 0 && (
              <div className="m-auto text-center">
                <Bot className="mx-auto mb-3 h-10 w-10 text-muted-foreground" />

                <p className="font-medium">
                  Bonjour ! Comment puis-je t'aider ?
                </p>

                <p className="mt-1 text-sm text-muted-foreground">
                  Écris ton premier message ci-dessous.
                </p>
              </div>
            )}

            {messages.map((msg, index) => (
              <div
                key={msg.id ?? index}
                className={`flex items-start gap-2 ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                {msg.role === "assistant" && (
                  <Bot className="mt-2 h-5 w-5 shrink-0" />
                )}

                <div
                  className={`max-w-[85%] rounded-lg px-4 py-3 ${
                    msg.role === "user"
                      ? "whitespace-pre-wrap bg-primary text-primary-foreground"
                      : "bg-muted text-foreground"
                  }`}
                >
                  {msg.role === "user" ? (
                    msg.content
                  ) : (
                    <div
                      className="
                        break-words text-sm leading-7
                        [&_h1]:mb-3 [&_h1]:mt-4 [&_h1]:text-xl [&_h1]:font-bold
                        [&_h2]:mb-2 [&_h2]:mt-4 [&_h2]:text-lg [&_h2]:font-semibold
                        [&_h3]:mb-2 [&_h3]:mt-3 [&_h3]:font-semibold
                        [&_p]:my-2
                        [&_strong]:font-bold
                        [&_ul]:my-2 [&_ul]:list-disc [&_ul]:pl-6
                        [&_ol]:my-2 [&_ol]:list-decimal [&_ol]:pl-6
                        [&_li]:my-1
                        [&_blockquote]:my-3 [&_blockquote]:border-l-4 [&_blockquote]:pl-3 [&_blockquote]:italic
                        [&_pre]:my-3 [&_pre]:overflow-x-auto [&_pre]:rounded-md [&_pre]:bg-slate-900 [&_pre]:p-3 [&_pre]:text-slate-100
                        [&_code]:rounded [&_code]:bg-background/70 [&_code]:px-1 [&_code]:font-mono [&_code]:text-sm
                        [&_pre_code]:bg-transparent [&_pre_code]:p-0
                        [&_hr]:my-4
                      "
                    >
                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        components={{
                          a: ({ href, children }) => (
                            <a
                              href={href}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-blue-600 underline"
                            >
                              {children}
                            </a>
                          ),
                          table: ({ children }) => (
                            <div className="my-3 overflow-x-auto">
                              <table className="w-full border-collapse text-left text-sm">
                                {children}
                              </table>
                            </div>
                          ),
                          th: ({ children }) => (
                            <th className="border px-3 py-2 font-semibold">
                              {children}
                            </th>
                          ),
                          td: ({ children }) => (
                            <td className="border px-3 py-2">
                              {children}
                            </td>
                          ),
                        }}
                      >
                        {normalizeMarkdown(msg.content)}
                      </ReactMarkdown>
                    </div>
                  )}
                </div>

                {msg.role === "user" && (
                  <User className="mt-2 h-5 w-5 shrink-0" />
                )}
              </div>
            ))}

            {loading && (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Bot className="h-5 w-5" />
                StudyMate réfléchit...
              </div>
            )}

            {error && (
              <p className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
                {error}
              </p>
            )}
          </div>

          <div className="flex gap-2 border-t pt-4">
            <Input
              placeholder="Écris ton message..."
              value={message}
              disabled={loading || historyLoading}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  handleSend();
                }
              }}
            />

            <Button
              onClick={handleSend}
              disabled={!message.trim() || loading || historyLoading}
            >
              <Send className="h-4 w-4" />
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
}

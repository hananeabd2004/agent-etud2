
"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { Send, Bot, User } from "lucide-react";

export default function ChatPage() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<
    { role: "user"; content: string }[]
  >([]);

  function handleSend() {
    if (!message.trim()) return;

    setMessages([...messages, { role: "user", content: message }]);
    setMessage("");
  }

  return (
    <div className="flex h-full flex-col gap-6 p-6">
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
          {messages.length === 0 ? (
            <div className="m-auto text-center">
              <Bot className="mx-auto mb-3 h-10 w-10 text-muted-foreground" />
              <p className="font-medium">Bonjour ! Comment puis-je t'aider ?</p>
              <p className="mt-1 text-sm text-muted-foreground">
                Écris ton premier message ci-dessous.
              </p>
            </div>
          ) : (
            messages.map((msg, index) => (
              <div key={index} className="flex justify-end gap-2">
                <div className="max-w-[75%] rounded-lg bg-primary px-4 py-2 text-primary-foreground">
                  {msg.content}
                </div>
                <User className="mt-2 h-5 w-5" />
              </div>
            ))
          )}
        </div>

        <div className="flex gap-2 border-t pt-4">
          <Input
            placeholder="Écris ton message..."
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") handleSend();
            }}
          />
          <Button onClick={handleSend} disabled={!message.trim()}>
            <Send className="h-4 w-4" />
          </Button>
        </div>
      </Card>
    </div>
  );
}

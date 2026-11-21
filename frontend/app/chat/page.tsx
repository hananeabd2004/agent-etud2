"use client";

import { CopilotChat } from "@copilotkit/react-core/v2";
import Sidebar from "@/components/sidebar";
import Navbar from "@/components/navbar";

export default function ChatPage() {
  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex flex-1 flex-col">
        <Navbar />

        <main className="flex h-[calc(100vh-4rem)] flex-1 flex-col p-4">
          <CopilotChat agentId="default" className="h-full" />
        </main>
      </div>
    </div>
  );
}

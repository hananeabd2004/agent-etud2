
"use client";

import type { ReactNode } from "react";
import { Suspense } from "react";
import { CopilotKitProvider } from "@copilotkit/react-core/v2";

export function Providers({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={children}>
      <CopilotKitProvider
        runtimeUrl="/api/copilotkit"
        agentId="default"
        useSingleEndpoint={true}
      >
        {children}
      </CopilotKitProvider>
    </Suspense>
  );
}

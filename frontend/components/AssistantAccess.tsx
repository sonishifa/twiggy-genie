"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { BACKEND_URL } from "@/lib/backend";
import { useAction } from "@/lib/use-action";
import { primaryButton, secondaryButton } from "./ui/button";
import { ErrorMessage } from "./ui/ErrorMessage";

const MCP_URL = `${BACKEND_URL}/mcp`;

export function AssistantAccess({
  initiallyActive,
}: {
  initiallyActive: boolean;
}) {
  const [isActive, setIsActive] = useState(initiallyActive);
  const [token, setToken] = useState<string>();
  const { error, isPending, run } = useAction();

  // Next.js keeps a page's state after leaving it, but the token is shown only once.
  useEffect(() => () => setToken(undefined), []);

  const create = () =>
    run(async () => {
      const created = await api<{ token: string }>("tokens/mcp", {
        method: "POST",
      });
      setToken(created.token);
      setIsActive(true);
    });

  const revoke = () =>
    run(async () => {
      await api("tokens/mcp", { method: "DELETE" });
      setToken(undefined);
      setIsActive(false);
    });

  return (
    <div className="flex flex-col items-start gap-5">
      {token && (
        <div className="flex w-full flex-col gap-4">
          <p className="font-semibold">
            Copy this now. It won&apos;t be shown again.
          </p>
          <CopyableText label="Access token" text={token} />
          <CopyableText
            label="Command for Claude Code"
            text={`claude mcp add --transport http twiggy ${MCP_URL} --header "Authorization: Bearer ${token}"`}
          />
        </div>
      )}
      <CopyableText label="Server address" text={MCP_URL} />
      <ErrorMessage>{error}</ErrorMessage>
      <div className="flex flex-wrap gap-3">
        <button className={primaryButton} onClick={create} disabled={isPending}>
          {isActive ? "Replace token" : "Create token"}
        </button>
        {isActive && (
          <button
            className={secondaryButton}
            onClick={revoke}
            disabled={isPending}
          >
            Revoke access
          </button>
        )}
      </div>
    </div>
  );
}

function CopyableText({ label, text }: { label: string; text: string }) {
  const [isCopied, setIsCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(text);
    setIsCopied(true);
  }

  return (
    <div className="w-full">
      <div className="mb-1.5 flex items-baseline justify-between gap-4">
        <span className="font-semibold">{label}</span>
        <button
          onClick={copy}
          aria-label={`Copy ${label.toLowerCase()}`}
          className="min-h-6 font-semibold text-leaf"
        >
          {isCopied ? "Copied" : "Copy"}
        </button>
      </div>
      <code className="block rounded-lg bg-mist p-3 text-sm break-all">
        {text}
      </code>
    </div>
  );
}

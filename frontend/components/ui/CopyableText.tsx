"use client";

import { useState } from "react";

export function CopyableText({ label, text }: { label: string; text: string }) {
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
          className="min-h-6 font-semibold text-jamun"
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

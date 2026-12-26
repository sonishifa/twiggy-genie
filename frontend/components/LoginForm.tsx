"use client";

import { api } from "@/lib/api";
import { startFresh } from "@/lib/start-fresh";
import { useSubmit } from "@/lib/use-action";
import { CredentialFields } from "./CredentialFields";
import { primaryButton } from "./ui/button";
import { ErrorMessage } from "./ui/ErrorMessage";

export function LoginForm() {
  const { error, isPending, onSubmit } = useSubmit(async (form) => {
    await api("auth/login", { method: "POST", body: Object.fromEntries(form) });
    startFresh("/profile");
  });

  return (
    <form method="post" onSubmit={onSubmit} className="flex flex-col gap-5">
      <CredentialFields isNewAccount={false} />
      <ErrorMessage>{error}</ErrorMessage>
      <button className={primaryButton} disabled={isPending}>
        Log in
      </button>
    </form>
  );
}

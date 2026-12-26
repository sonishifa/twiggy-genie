"use client";

import { api } from "@/lib/api";
import { startFresh } from "@/lib/start-fresh";
import { useSubmit } from "@/lib/use-action";
import { CredentialFields } from "./CredentialFields";
import { primaryButton } from "./ui/button";
import { ErrorMessage } from "./ui/ErrorMessage";
import { TextField } from "./ui/Field";

export function SignupForm() {
  const { error, isPending, onSubmit } = useSubmit(async (form) => {
    const body = Object.fromEntries(form);
    await api("auth/signup", { method: "POST", body });
    startFresh("/chat");
  });

  return (
    <form method="post" onSubmit={onSubmit} className="flex flex-col gap-5">
      <TextField
        label="Name"
        name="name"
        autoComplete="name"
        required
        maxLength={200}
      />
      <CredentialFields isNewAccount />
      <ErrorMessage>{error}</ErrorMessage>
      <button className={primaryButton} disabled={isPending}>
        Create account
      </button>
    </form>
  );
}

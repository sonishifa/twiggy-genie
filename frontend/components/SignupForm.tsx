"use client";

import { api } from "@/lib/api";
import { profileFromForm } from "@/lib/profile";
import { startFresh } from "@/lib/start-fresh";
import { useSubmit } from "@/lib/use-action";
import { CredentialFields } from "./CredentialFields";
import { ProfileFields } from "./ProfileFields";
import { primaryButton } from "./ui/button";
import { ErrorMessage } from "./ui/ErrorMessage";

export function SignupForm() {
  const { error, isPending, onSubmit } = useSubmit(async (form) => {
    const body = {
      email: form.get("email"),
      password: form.get("password"),
      profile: profileFromForm(form),
    };
    await api("auth/signup", { method: "POST", body });
    startFresh("/profile");
  });

  return (
    <form method="post" onSubmit={onSubmit} className="flex flex-col gap-5">
      <CredentialFields isNewAccount />
      <ProfileFields />
      <ErrorMessage>{error}</ErrorMessage>
      <button className={primaryButton} disabled={isPending}>
        Create account
      </button>
    </form>
  );
}

"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { type Profile, profileFromForm } from "@/lib/profile";
import { useSubmit } from "@/lib/use-action";
import { ProfileFields } from "./ProfileFields";
import { primaryButton } from "./ui/button";
import { ErrorMessage } from "./ui/ErrorMessage";

export function ProfileForm({ profile }: { profile: Profile }) {
  const [isSaved, setIsSaved] = useState(false);
  const { error, isPending, onSubmit } = useSubmit(async (form) => {
    await api("profile", { method: "PUT", body: profileFromForm(form) });
    setIsSaved(true);
  });

  return (
    <form
      onSubmit={onSubmit}
      onChange={() => setIsSaved(false)}
      className="flex flex-col gap-5"
    >
      <ProfileFields profile={profile} />
      <ErrorMessage>{error}</ErrorMessage>
      <div className="flex items-center gap-4">
        <button className={primaryButton} disabled={isPending}>
          Save changes
        </button>
        <p role="status" className="text-muted">
          {isSaved && !error && "Saved"}
        </p>
      </div>
    </form>
  );
}

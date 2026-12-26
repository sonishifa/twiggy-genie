"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { profileFromForm, type SavedProfile } from "@/lib/profile";
import { useSubmit } from "@/lib/use-action";
import { AllergyFields } from "./AllergyFields";
import { DietChoice } from "./DietChoice";
import { LocationFields } from "./location/LocationFields";
import { primaryButton } from "./ui/button";
import { ErrorMessage } from "./ui/ErrorMessage";
import { TextField } from "./ui/Field";

export function ProfileForm({ profile }: { profile: SavedProfile }) {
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
      <TextField
        label="Name"
        name="name"
        defaultValue={profile.name}
        autoComplete="name"
        required
        maxLength={200}
      />
      <LocationFields
        profile={profile}
        hint="Choosing another city empties your cart."
      />
      <DietChoice diet={profile.diet} />
      <AllergyFields allergens={profile.allergens} />
      <TextField
        label="Budget per order in ₹ (optional)"
        name="budget"
        type="number"
        inputMode="numeric"
        defaultValue={profile.budget ?? ""}
        hint="Genie warns you when an order costs more than this."
        min={1}
        max={100000}
      />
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

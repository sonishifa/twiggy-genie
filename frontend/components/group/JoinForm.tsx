import { api } from "@/lib/api";
import { dietFromForm } from "@/lib/profile";
import { useSubmit } from "@/lib/use-action";
import { AllergyFields } from "../AllergyFields";
import { DietChoice } from "../DietChoice";
import { primaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";
import { TextField } from "../ui/Field";

export function JoinForm({
  code,
  onJoined,
}: {
  code: string;
  onJoined: () => Promise<void>;
}) {
  const { error, isPending, onSubmit } = useSubmit(async (form) => {
    const body = { name: form.get("name"), ...dietFromForm(form) };
    await api(`groups/${code}/members`, { method: "POST", body });
    await onJoined();
  });

  return (
    <form onSubmit={onSubmit} className="flex max-w-md flex-col gap-5">
      <p className="text-muted">
        Join to add your own dishes. You don&apos;t need an account.
      </p>
      <TextField
        label="Your name"
        name="name"
        autoComplete="given-name"
        required
        maxLength={40}
      />
      <DietChoice />
      <AllergyFields />
      <ErrorMessage>{error}</ErrorMessage>
      <button className={primaryButton} disabled={isPending}>
        Join the order
      </button>
    </form>
  );
}

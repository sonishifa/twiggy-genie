import { api } from "@/lib/api";
import type { SavedProfile } from "@/lib/profile";
import { useSubmit } from "@/lib/use-action";
import { DietChoice } from "../DietChoice";
import { LocationFields } from "../LocationFields";
import { primaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Composer } from "./Composer";
import { UserMessage } from "./UserMessage";

type FirstVisitProps = {
  profile: SavedProfile;
  /** What they asked for already. Genie answers it as soon as the questions are done. */
  message?: string;
  onMessage: (text: string) => void;
  onReady: (profile: SavedProfile) => void;
};

/** Asks the two things Genie cannot choose food without. */
export function FirstVisit({
  profile,
  message,
  onMessage,
  onReady,
}: FirstVisitProps) {
  const { error, isPending, onSubmit } = useSubmit(async (form) => {
    const body = {
      name: profile.name,
      allergens: profile.allergens,
      ...Object.fromEntries(form),
    };
    onReady(await api<SavedProfile>("profile", { method: "PUT", body }));
  });

  return (
    <div className="mx-auto flex max-w-xl flex-col gap-5">
      <h1 className="text-4xl">Hi {profile.name}!</h1>
      {message && <UserMessage text={message} />}
      <form
        onSubmit={onSubmit}
        className="flex flex-col gap-5 rounded-2xl bg-mist p-5"
      >
        <p>
          {message
            ? "On it! I just need two things first."
            : "Two quick things, then tell me what you're craving."}
        </p>
        <LocationFields profile={profile} />
        <DietChoice diet={profile.diet} />
        <p className="text-sm text-muted">
          You can change both at any time. Allergic to something? Just tell me
          when you order.
        </p>
        <ErrorMessage>{error}</ErrorMessage>
        <button className={primaryButton} disabled={isPending}>
          {message ? "Find my food" : "Start ordering"}
        </button>
      </form>
      <Composer isBusy={isPending} onSend={onMessage} />
    </div>
  );
}

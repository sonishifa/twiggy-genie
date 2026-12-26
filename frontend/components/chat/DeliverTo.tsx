import { useState } from "react";
import { api } from "@/lib/api";
import type { SavedProfile } from "@/lib/profile";
import { useSubmit } from "@/lib/use-action";
import { LocationFields } from "../LocationFields";
import { primaryButton, secondaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";

type DeliverToProps = {
  profile: SavedProfile;
  hasCart: boolean;
  isBusy: boolean;
  onChange: (profile: SavedProfile) => void;
};

/** Shows where food will arrive, and lets people change it for this trip. */
export function DeliverTo({
  profile,
  hasCart,
  isBusy,
  onChange,
}: DeliverToProps) {
  const [isOpen, setIsOpen] = useState(false);
  const { error, isPending, onSubmit } = useSubmit(async (form) => {
    const body = Object.fromEntries(form);
    onChange(
      await api<SavedProfile>("profile/location", { method: "PUT", body }),
    );
    setIsOpen(false);
  });

  return (
    <div className="flex flex-col gap-3">
      <button
        aria-expanded={isOpen}
        onClick={() => setIsOpen(!isOpen)}
        className="flex min-h-11 max-w-full items-center gap-2 self-start"
      >
        <span className="text-muted">Deliver to</span>
        <span className="truncate font-semibold">
          {profile.address}, {profile.city}
        </span>
        <span aria-hidden className="text-muted">
          ▾
        </span>
      </button>
      {isOpen && (
        <form
          onSubmit={onSubmit}
          className="flex flex-col gap-4 rounded-2xl bg-mist p-5"
        >
          <LocationFields
            profile={profile}
            hint={
              hasCart ? "Choosing another city empties your cart." : undefined
            }
          />
          <ErrorMessage>{error}</ErrorMessage>
          <div className="flex gap-3">
            <button className={primaryButton} disabled={isBusy || isPending}>
              Deliver here
            </button>
            <button
              type="button"
              className={secondaryButton}
              onClick={() => setIsOpen(false)}
            >
              Cancel
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

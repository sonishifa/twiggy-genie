import { type ReactNode, type SubmitEvent, useState } from "react";
import { api } from "@/lib/api";
import type { SavedProfile } from "@/lib/profile";
import { useAction } from "@/lib/use-action";
import { primaryButton, secondaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Icon } from "../ui/Icon";
import { LocationFields } from "./LocationFields";
import { SaveAs } from "./SaveAs";
import { type SavedAddress, SavedAddresses } from "./SavedAddresses";

type DeliverToProps = {
  profile: SavedProfile;
  hasCart: boolean;
  isBusy: boolean;
  onChange: (profile: SavedProfile) => void;
  /** Shown at the end of the row. */
  children?: ReactNode;
};

/** Shows where food will arrive, and lets people change it for this trip. */
export function DeliverTo({
  profile,
  hasCart,
  isBusy,
  onChange,
  children,
}: DeliverToProps) {
  const [isOpen, setIsOpen] = useState(false);
  const { error, isPending, run } = useAction();

  const deliverTo = async (body: unknown) => {
    onChange(
      await api<SavedProfile>("profile/location", { method: "PUT", body }),
    );
    setIsOpen(false);
  };
  const pick = ({ address, city, lat, lng }: SavedAddress) =>
    run(() => deliverTo({ address, city, lat, lng }));

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    run(async () => {
      if (body.label) await api("addresses", { method: "POST", body });
      await deliverTo(body);
    });
  }

  return (
    <div className="flex shrink-0 flex-col bg-jamun px-5 text-white md:px-8 md:pt-3">
      <div className="flex items-center justify-between gap-4">
        <button
          aria-expanded={isOpen}
          onClick={() => setIsOpen(!isOpen)}
          className="flex min-h-11 min-w-0 items-center gap-2"
        >
          <Icon name="pin" className="size-6 text-mango" />
          <span className="shrink-0">Deliver to</span>
          <span className="truncate font-semibold">
            {profile.address}, {profile.city}
          </span>
          <Icon name="down" className="size-5" />
        </button>
        {children}
      </div>
      {isOpen && (
        <form
          onSubmit={submit}
          className="mt-1 mb-4 max-h-[70dvh] overflow-y-auto rounded-3xl bg-card p-5 text-ink"
        >
          <SavedAddresses isBusy={isBusy || isPending} onPick={pick} />
          <LocationFields
            profile={profile}
            hint={
              hasCart ? "Choosing another city empties your cart." : undefined
            }
          />
          <SaveAs />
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

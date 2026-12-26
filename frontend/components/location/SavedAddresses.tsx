import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { components } from "@/lib/api-types";
import { useAction } from "@/lib/use-action";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Icon } from "../ui/Icon";

export type SavedAddress = components["schemas"]["AddressView"];

type SavedAddressesProps = {
  isBusy: boolean;
  onPick: (address: SavedAddress) => void;
};

export function SavedAddresses({ isBusy, onPick }: SavedAddressesProps) {
  const [addresses, setAddresses] = useState<SavedAddress[]>([]);
  const { error, isPending, run } = useAction();

  useEffect(() => {
    run(async () => setAddresses(await api<SavedAddress[]>("addresses")));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const remove = (id: string) =>
    run(async () => {
      await api(`addresses/${id}`, { method: "DELETE" });
      setAddresses(addresses.filter((address) => address.id !== id));
    });

  if (addresses.length === 0) return <ErrorMessage>{error}</ErrorMessage>;
  return (
    <section aria-label="Saved addresses">
      <ErrorMessage>{error}</ErrorMessage>
      <ul className="divide-y divide-line">
        {addresses.map((address) => (
          <li key={address.id} className="flex items-center gap-2">
            <button
              type="button"
              disabled={isBusy || isPending}
              onClick={() => onPick(address)}
              className="flex min-h-14 min-w-0 flex-1 items-center gap-3 text-left"
            >
              <Icon name="home" className="size-6 text-jamun" />
              <span className="min-w-0">
                <strong className="block">{address.label}</strong>
                <span className="block truncate text-sm text-muted">
                  {address.address}, {address.city}
                </span>
              </span>
            </button>
            <button
              type="button"
              aria-label={`Remove ${address.label}`}
              disabled={isPending}
              onClick={() => remove(address.id)}
              className="grid size-11 place-items-center text-muted"
            >
              <Icon name="close" className="size-5" />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

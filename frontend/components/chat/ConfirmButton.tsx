import type { Confirmation } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { primaryButton } from "../ui/button";

export function ConfirmButton({
  confirmation: { id, total, isSecond },
  isBusy,
  onConfirm,
}: {
  confirmation: Confirmation;
  isBusy: boolean;
  onConfirm: (id: string) => void;
}) {
  return (
    <div className="flex flex-col gap-2">
      {isSecond && <p>This is a large order. Please confirm once more.</p>}
      <button
        className={`${primaryButton} w-full`}
        disabled={isBusy}
        onClick={() => onConfirm(id)}
      >
        {isSecond ? "Yes, order for" : "Confirm order for"} {rupees(total)}
      </button>
    </div>
  );
}

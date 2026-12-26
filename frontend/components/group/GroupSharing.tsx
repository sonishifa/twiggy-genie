import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { components } from "@/lib/api-types";
import { formatTime } from "@/lib/format";
import { useAction } from "@/lib/use-action";
import { usePolling } from "@/lib/use-polling";
import { secondaryButton } from "../ui/button";
import { CopyableText } from "../ui/CopyableText";
import { ErrorMessage } from "../ui/ErrorMessage";

type Invite = components["schemas"]["GroupInvite"];

/** Lets the host share a link so friends can add dishes to this cart. */
export function GroupSharing({
  onCartMayChange,
}: {
  onCartMayChange: () => void;
}) {
  const [invite, setInvite] = useState<Invite | null>(null);
  const { error, isPending, run } = useAction();

  useEffect(() => {
    api<Invite | null>("groups/mine").then(setInvite, () => undefined);
  }, []);
  usePolling(onCartMayChange, invite !== null);

  const share = () =>
    run(async () => setInvite(await api<Invite>("groups", { method: "POST" })));
  const stop = () =>
    run(async () => {
      await api("groups/mine", { method: "DELETE" });
      setInvite(null);
    });

  return (
    <div className="flex flex-col gap-3">
      {invite ? (
        <>
          <CopyableText
            label="Link for friends"
            text={`${window.location.origin}/g/${invite.code}`}
          />
          <p className="text-sm text-muted">
            Friends can add dishes until {formatTime(invite.expires_at)}. Only
            you can order.
          </p>
          <button
            className={secondaryButton}
            disabled={isPending}
            onClick={stop}
          >
            Stop sharing
          </button>
        </>
      ) : (
        <button
          className={secondaryButton}
          disabled={isPending}
          onClick={share}
        >
          Order with friends
        </button>
      )}
      <ErrorMessage>{error}</ErrorMessage>
    </div>
  );
}

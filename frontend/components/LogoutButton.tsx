"use client";

import { api } from "@/lib/api";
import { startFresh } from "@/lib/start-fresh";
import { useAction } from "@/lib/use-action";
import { ErrorMessage } from "./ui/ErrorMessage";

export function LogoutButton() {
  const { error, isPending, run } = useAction();

  const logOut = () =>
    run(async () => {
      await api("auth/logout", { method: "POST" });
      startFresh("/");
    });

  return (
    <div className="flex items-center gap-4">
      <ErrorMessage>{error}</ErrorMessage>
      <button
        onClick={logOut}
        disabled={isPending}
        className="min-h-11 font-semibold text-muted"
      >
        Log out
      </button>
    </div>
  );
}

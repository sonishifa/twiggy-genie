"use client";

import { useState } from "react";
import { ApiError } from "@/lib/api";
import { type GroupVisit, visitGroup } from "@/lib/group";
import { usePolling } from "@/lib/use-polling";
import { ErrorMessage } from "../ui/ErrorMessage";
import { FriendMenu } from "./FriendMenu";
import { JoinForm } from "./JoinForm";
import { SharedTable } from "./SharedTable";

/** What a friend sees after opening the host's link. */
export function GroupOrder({ code }: { code: string }) {
  const [visit, setVisit] = useState<GroupVisit>();
  const [error, setError] = useState<string>();

  async function refresh() {
    try {
      setVisit(await visitGroup(code));
      setError(undefined);
    } catch (problem) {
      setError(
        problem instanceof ApiError
          ? problem.message
          : "Twiggy can't be reached.",
      );
    }
  }

  usePolling(refresh, !visit || visit.group.is_open);

  if (!visit)
    return (
      <div className="mx-auto max-w-6xl px-5 pt-8">
        {error ? <ErrorMessage>{error}</ErrorMessage> : <p>Loading…</p>}
      </div>
    );
  const {
    host_name: host,
    restaurant_name: restaurant,
    is_open: isOpen,
  } = visit.group;

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6 px-5 pt-8 pb-16">
      <h1 className="text-title">
        {host} is ordering{restaurant && ` from ${restaurant}`}
      </h1>
      <ErrorMessage>{error}</ErrorMessage>
      {!isOpen && (
        <p className="text-lg">
          This group order is closed. {host} may have placed the order.
        </p>
      )}
      {isOpen && visit.kind === "visitor" && (
        <JoinForm code={code} onJoined={refresh} />
      )}
      {isOpen && visit.kind === "member" && (
        <div className="grid gap-8 md:grid-cols-[1fr_20rem]">
          <FriendMenu
            key={restaurant}
            code={code}
            table={visit.group}
            onChange={(group) => setVisit({ kind: "member", group })}
          />
          <SharedTable table={visit.group} />
        </div>
      )}
    </div>
  );
}

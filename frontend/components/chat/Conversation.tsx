import Link from "next/link";
import type { ReactNode } from "react";
import type { Chat, ChatEntry } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { secondaryButton } from "../ui/button";
import { BoldText } from "./BoldText";
import { DishTiles } from "./DishTiles";
import { ToolTrace } from "./ToolTrace";
import { UserMessage } from "./UserMessage";

export function Conversation({
  chat,
  onSend,
  children,
}: {
  chat: Chat;
  onSend: (text: string) => void;
  /** Shown after the last message. */
  children: ReactNode;
}) {
  const { entries, isReplying } = chat;
  const lastQuestion = entries.findLast((entry) => entry.kind === "user");
  const canRetry = !isReplying && entries.at(-1)?.kind === "error";

  return (
    // A reversed column keeps the newest message in view as it grows.
    <div className="flex min-h-0 flex-1 flex-col-reverse overflow-y-auto px-5 md:px-8">
      <div
        role="log"
        aria-busy={isReplying}
        className="mt-auto flex flex-col gap-3 py-4"
      >
        {entries.map((entry, index) => (
          <Entry
            key={index}
            entry={entry}
            isReplying={isReplying}
            onSend={onSend}
          />
        ))}
        {isReplying && (
          <p className="animate-pulse text-muted">Genie is on it…</p>
        )}
        {canRetry && lastQuestion && (
          <button
            className={`${secondaryButton} self-start`}
            onClick={() => onSend(lastQuestion.text)}
          >
            Try again
          </button>
        )}
        {children}
      </div>
    </div>
  );
}

type EntryProps = {
  entry: ChatEntry;
  isReplying: boolean;
  onSend: (text: string) => void;
};

function Entry({ entry, isReplying, onSend }: EntryProps) {
  switch (entry.kind) {
    case "user":
      return <UserMessage text={entry.text} />;
    case "genie":
      return (
        <p className="max-w-[85%] self-start rounded-2xl rounded-bl-md bg-mist px-4 py-3 wrap-anywhere whitespace-pre-wrap">
          <BoldText>{entry.text.trim()}</BoldText>
        </p>
      );
    case "tool":
      return <ToolTrace entry={entry} />;
    case "options":
      return (
        <DishTiles
          label="Dishes to choose from"
          dishes={entry.dishes}
          isBusy={isReplying}
          onPick={onSend}
        />
      );
    case "order":
      return (
        <div className="self-start rounded-2xl rounded-bl-md bg-mango px-4 py-3">
          <p className="font-semibold">
            Order placed · {rupees(entry.order.total)}
          </p>
          <p>
            {entry.order.restaurant_name}, in about {entry.order.eta_minutes}{" "}
            minutes.{" "}
            <Link
              href={`/orders/${entry.order.id}`}
              className="font-semibold underline"
            >
              Track it
            </Link>
          </p>
        </div>
      );
    case "status":
      return (
        <p className="self-start border-l-4 border-mango pl-3 font-semibold">
          {entry.text}
        </p>
      );
    case "error":
      return <p className="font-medium text-chilli">{entry.text}</p>;
  }
}

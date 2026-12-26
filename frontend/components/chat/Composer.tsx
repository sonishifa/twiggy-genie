import type { SubmitEvent } from "react";
import { primaryButton } from "../ui/button";

export function Composer({
  isBusy,
  onSend,
}: {
  isBusy: boolean;
  onSend: (text: string) => void;
}) {
  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const text = String(new FormData(form).get("message")).trim();
    if (!text || isBusy) return;
    onSend(text);
    form.reset();
  }

  return (
    <form onSubmit={submit} className="flex gap-2">
      <input
        name="message"
        aria-label="Message Genie"
        placeholder="Tell Genie what you want"
        autoComplete="off"
        maxLength={2000}
        className="min-h-11 min-w-0 flex-1 rounded-full border border-line bg-paper px-5"
      />
      <button className={primaryButton} disabled={isBusy}>
        Send
      </button>
    </form>
  );
}

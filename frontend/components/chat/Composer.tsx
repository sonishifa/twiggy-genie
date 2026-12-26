import dynamic from "next/dynamic";
import { type SubmitEvent, useRef } from "react";
import { primaryButton } from "../ui/button";

// Only browsers know whether they support voice, so this never renders on the server.
const VoiceControls = dynamic(
  () => import("./VoiceControls").then((module) => module.VoiceControls),
  { ssr: false },
);

type ComposerProps = {
  isBusy: boolean;
  latestReply?: string;
  onSend: (text: string) => void;
};

export function Composer({ isBusy, latestReply, onSend }: ComposerProps) {
  const input = useRef<HTMLInputElement>(null);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.current!.value.trim();
    if (!text || isBusy) return;
    onSend(text);
    event.currentTarget.reset();
  }

  /** Speech is only written into the box, so people can check it before sending. */
  function showHeard(text: string) {
    input.current!.value = text;
    input.current!.focus();
  }

  return (
    <div className="flex flex-col gap-2">
      <form onSubmit={submit} className="flex gap-2">
        <input
          ref={input}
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
      <VoiceControls onHeard={showHeard} latestReply={latestReply} />
    </div>
  );
}

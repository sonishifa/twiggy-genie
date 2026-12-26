"use client";

import { useEffect, useRef, useState } from "react";
import {
  canSpeak,
  getRecognition,
  type Recognition,
  speak,
  type SpeechLanguage,
} from "@/lib/speech";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Icon } from "../ui/Icon";

const PROBLEMS: Record<string, string> = {
  "not-allowed": "Allow the microphone in your browser to speak to Genie.",
  "no-speech": "I didn't hear anything. Please try again.",
};
const CONTROL =
  "flex min-h-11 items-center gap-1.5 rounded-full border border-line bg-card px-4 font-semibold";

export function VoiceControls({
  onHeard,
  latestReply,
}: {
  onHeard: (text: string) => void;
  latestReply?: string;
}) {
  const recognition = useRef<Recognition>(undefined);
  const [language, setLanguage] = useState<SpeechLanguage>("en-IN");
  const [isListening, setIsListening] = useState(false);
  const [readsAloud, setReadsAloud] = useState(false);
  const [problem, setProblem] = useState<string>();
  const SpeechRecognition = getRecognition();

  useEffect(() => () => recognition.current?.abort(), []);

  useEffect(() => {
    if (!readsAloud || !latestReply) return;
    speak(latestReply, language);
    return () => speechSynthesis.cancel();
  }, [readsAloud, latestReply, language]);

  function listen(Recognizer: new () => Recognition) {
    const session = new Recognizer();
    session.lang = language;
    session.interimResults = true;
    session.onresult = ({ results }) =>
      onHeard(Array.from(results, (result) => result[0].transcript).join(""));
    session.onerror = ({ error }) =>
      setProblem(
        PROBLEMS[error] ??
          "Voice isn't working right now. You can type instead.",
      );
    session.onend = () => setIsListening(false);
    recognition.current = session;
    setProblem(undefined);
    setIsListening(true);
    session.start();
  }

  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      {SpeechRecognition && (
        <button
          type="button"
          aria-pressed={isListening}
          onClick={() =>
            isListening
              ? recognition.current?.stop()
              : listen(SpeechRecognition)
          }
          className={`${CONTROL} aria-pressed:bg-mango`}
        >
          <Icon name="mic" className="size-5" />
          {isListening ? "Listening… tap to stop" : "Speak"}
        </button>
      )}
      <select
        aria-label="Voice language"
        value={language}
        onChange={(event) => setLanguage(event.target.value as SpeechLanguage)}
        className={CONTROL}
      >
        <option value="en-IN">English</option>
        <option value="hi-IN">हिन्दी</option>
      </select>
      {canSpeak() && (
        <button
          type="button"
          aria-pressed={readsAloud}
          onClick={() => setReadsAloud(!readsAloud)}
          className={`${CONTROL} aria-pressed:bg-mist`}
        >
          <Icon name="sound" className="size-5" />
          {readsAloud ? "Mute replies" : "Read replies aloud"}
        </button>
      )}
      <ErrorMessage>{problem}</ErrorMessage>
    </div>
  );
}

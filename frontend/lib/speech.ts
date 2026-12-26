export type SpeechLanguage = "en-IN" | "hi-IN";

/** The parts of the Web Speech API used here, which TypeScript does not describe yet. */
export type Recognition = {
  lang: string;
  interimResults: boolean;
  onresult: (event: {
    results: Iterable<{ 0: { transcript: string } }>;
  }) => void;
  onerror: (event: { error: string }) => void;
  onend: () => void;
  start: () => void;
  stop: () => void;
  abort: () => void;
};

/** Missing in browsers that cannot turn speech into text, such as Firefox. */
export function getRecognition(): (new () => Recognition) | undefined {
  const browser = window as {
    SpeechRecognition?: new () => Recognition;
    webkitSpeechRecognition?: new () => Recognition;
  };
  return browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
}

export const canSpeak = () => "speechSynthesis" in window;

export function speak(text: string, language: SpeechLanguage) {
  const spoken = new SpeechSynthesisUtterance(text.replaceAll("**", ""));
  spoken.lang = language;
  speechSynthesis.cancel();
  speechSynthesis.speak(spoken);
}

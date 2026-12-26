const EXAMPLES = [
  "Something spicy under ₹300",
  "Dinner for two in 40 minutes",
  "My usual, please",
  "Kuch meetha mangwa do, 200 ke andar",
];

export function Suggestions({ onPick }: { onPick: (text: string) => void }) {
  return (
    <div className="flex flex-1 flex-col justify-center gap-5">
      <h1 className="text-4xl">What are you hungry for?</h1>
      <ul className="flex flex-wrap gap-2">
        {EXAMPLES.map((example) => (
          <li key={example}>
            <button
              onClick={() => onPick(example)}
              className="min-h-11 rounded-full bg-mist px-4 text-left hover:bg-line"
            >
              {example}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

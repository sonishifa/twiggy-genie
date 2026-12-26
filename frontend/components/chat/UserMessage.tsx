export function UserMessage({ text }: { text: string }) {
  return (
    <p className="max-w-[85%] self-end rounded-2xl rounded-br-md bg-jamun px-4 py-3 wrap-anywhere whitespace-pre-wrap text-white">
      {text}
    </p>
  );
}

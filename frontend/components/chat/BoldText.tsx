/** Shows **bold** text from Genie. Everything else, HTML included, stays plain text. */
export function BoldText({ children }: { children: string }) {
  return children
    .split(/\*\*(.+?)\*\*/)
    .map((part, index) =>
      index % 2 ? <strong key={index}>{part}</strong> : part,
    );
}

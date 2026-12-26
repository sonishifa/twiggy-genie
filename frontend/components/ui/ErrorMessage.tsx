export function ErrorMessage({ children }: { children?: string }) {
  return (
    <p role="alert" className="font-medium text-chilli empty:hidden">
      {children}
    </p>
  );
}

import { Logo } from "@/components/Logo";

export default function VisitorLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <header className="mx-auto w-full max-w-5xl px-5 py-5">
        <Logo href="/" />
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-5 pb-16">
        {children}
      </main>
    </>
  );
}

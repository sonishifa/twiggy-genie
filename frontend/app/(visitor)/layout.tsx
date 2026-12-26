import Link from "next/link";
import { Logo } from "@/components/brand/Logo";

export default function VisitorLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <header className="bg-jamun text-white shadow-[0_1px_0] shadow-jamun">
        <div className="mx-auto w-full max-w-6xl px-5 py-3">
          <Logo href="/" />
        </div>
      </header>
      <main className="flex-1">{children}</main>
      <footer className="mx-auto w-full max-w-6xl px-5 py-6 text-sm text-muted">
        <Link href="/credits" className="underline">
          Photo credits
        </Link>
      </footer>
    </>
  );
}

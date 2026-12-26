import { Logo } from "@/components/Logo";
import { LogoutButton } from "@/components/LogoutButton";

export default function SignedInLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <header className="border-b border-line">
        <div className="mx-auto flex w-full max-w-5xl items-center justify-between px-5 py-3">
          <Logo href="/profile" />
          <LogoutButton />
        </div>
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-5 pt-10 pb-16">
        {children}
      </main>
    </>
  );
}

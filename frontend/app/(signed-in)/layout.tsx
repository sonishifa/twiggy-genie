import { Logo } from "@/components/Logo";
import { LogoutButton } from "@/components/LogoutButton";
import { NavLink } from "@/components/NavLink";

export default function SignedInLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <header className="border-b border-line">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-x-6 px-5 py-2">
          <Logo href="/chat" />
          <nav aria-label="Main" className="flex items-center gap-4 sm:gap-6">
            <NavLink href="/chat">Chat</NavLink>
            <NavLink href="/orders">Orders</NavLink>
            <NavLink href="/profile">Profile</NavLink>
            <LogoutButton />
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-5 py-6">
        {children}
      </main>
    </>
  );
}

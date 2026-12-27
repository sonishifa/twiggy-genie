import { Logo } from "@/components/brand/Logo";
import { NavLink } from "@/components/NavLink";

export default function SignedInLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <header className="bg-jamun text-white shadow-[0_0.0625rem_0] shadow-jamun">
        <div className="mx-auto flex w-full max-w-6xl items-center justify-between px-5 py-2">
          <Logo href="/chat" />
          <nav
            aria-label="Main"
            className="fixed inset-x-0 bottom-0 z-20 flex border-t border-line bg-card pb-[env(safe-area-inset-bottom)] sm:static sm:gap-7 sm:border-0 sm:bg-transparent sm:pb-0"
          >
            <NavLink href="/chat" icon="chat">
              Chat
            </NavLink>
            <NavLink href="/orders" icon="bag">
              Orders
            </NavLink>
            <NavLink href="/foodie" icon="star">
              Foodie
            </NavLink>
            <NavLink href="/profile" icon="person">
              Profile
            </NavLink>
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-5 pt-6 pb-24 sm:pb-8">
        {children}
      </main>
    </>
  );
}

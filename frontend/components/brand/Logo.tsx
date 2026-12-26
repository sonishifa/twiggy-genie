import Link from "next/link";
import { LogoMark } from "./LogoMark";

export function Logo({ href }: { href: "/" | "/chat" }) {
  return (
    <Link
      href={href}
      className="flex min-h-11 items-center gap-2 font-display text-2xl leading-none font-extrabold tracking-tight"
    >
      <LogoMark className="h-10 w-auto" />
      twiggy genie
    </Link>
  );
}

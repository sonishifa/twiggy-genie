import Link from "next/link";

export function Logo({ href }: { href: "/" | "/profile" }) {
  return (
    <Link href={href} className="font-display text-xl font-bold tracking-tight">
      Twiggy <span className="text-leaf">Genie</span>
    </Link>
  );
}

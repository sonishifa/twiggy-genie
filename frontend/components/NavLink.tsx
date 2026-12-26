"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function NavLink({
  href,
  children,
}: {
  href: "/chat" | "/orders" | "/profile";
  children: string;
}) {
  const isCurrent = usePathname() === href;
  return (
    <Link
      href={href}
      aria-current={isCurrent ? "page" : undefined}
      className="flex min-h-11 items-center font-semibold text-muted aria-[current]:text-leaf"
    >
      {children}
    </Link>
  );
}

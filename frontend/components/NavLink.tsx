"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";
import { Icon, type IconName } from "./ui/Icon";

type NavLinkProps = {
  href: "/chat" | "/orders" | "/foodie" | "/profile";
  icon: IconName;
  children: string;
};

/** The link shows at once. Which page is open is only known in the browser. */
export function NavLink(props: NavLinkProps) {
  return (
    <Suspense fallback={<Tab {...props} isCurrent={false} />}>
      <CurrentTab {...props} />
    </Suspense>
  );
}

function CurrentTab(props: NavLinkProps) {
  return <Tab {...props} isCurrent={usePathname().startsWith(props.href)} />;
}

function Tab({
  href,
  icon,
  children,
  isCurrent,
}: NavLinkProps & { isCurrent: boolean }) {
  return (
    <Link
      href={href}
      aria-current={isCurrent ? "page" : undefined}
      className="flex min-h-16 flex-1 flex-col items-center justify-center gap-0.5 text-sm font-semibold text-muted aria-[current]:text-jamun sm:min-h-11 sm:flex-row sm:gap-2 sm:text-base sm:text-white sm:aria-[current]:text-mango"
    >
      <Icon name={icon} />
      {children}
    </Link>
  );
}

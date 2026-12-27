import Link from "next/link";
import type { ReactNode } from "react";
import { Genie } from "./brand/Genie";

type AuthCardProps = {
  title: string;
  intro: string;
  children: ReactNode;
  other: { question: string; href: "/login" | "/signup"; label: string };
};

/** The frame that logging in and signing up share. */
export function AuthCard({ title, intro, children, other }: AuthCardProps) {
  return (
    <>
      <div className="h-44 rounded-b-[2.5rem] bg-jamun" />
      <section className="mx-auto -mt-40 max-w-md px-5 pb-10">
        <Genie className="mx-auto h-24" />
        <div className="-mt-4 rounded-3xl bg-card p-6 shadow-lg shadow-jamun/10 sm:p-8">
          <h1 className="text-title">{title}</h1>
          <p className="mt-1 mb-6 text-muted">{intro}</p>
          {children}
          <p className="mt-6 text-muted">
            {other.question}{" "}
            <Link
              href={other.href}
              className="font-semibold text-jamun underline"
            >
              {other.label}
            </Link>
          </p>
        </div>
      </section>
    </>
  );
}

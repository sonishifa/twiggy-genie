import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { AssistantAccess } from "@/components/AssistantAccess";
import { LogoutButton } from "@/components/LogoutButton";
import { ProfileForm } from "@/components/ProfileForm";
import { card } from "@/components/ui/card";
import type { SavedProfile } from "@/lib/profile";
import { readAsUser } from "@/lib/session";

export const metadata: Metadata = { title: "Profile" };

export default function ProfilePage() {
  return (
    <div className="grid gap-6 md:grid-cols-2 md:items-start">
      <section className={`${card} sm:p-7`}>
        <h1 className="mb-6 text-3xl">Your profile</h1>
        <Suspense fallback={<Loading />}>
          <SavedProfile />
        </Suspense>
      </section>
      <section className={`${card} sm:p-7`}>
        <h2 className="text-3xl">Order from your AI assistant</h2>
        <p className="mt-3 mb-6 text-muted">
          Connect Claude or any assistant that supports MCP. It follows the same
          diet, allergy and confirmation rules as Genie.
        </p>
        <Suspense fallback={<Loading />}>
          <SavedAccess />
        </Suspense>
      </section>
      <footer className="flex flex-wrap items-center justify-between gap-4 md:col-span-2">
        <LogoutButton />
        <Link href="/credits" className="text-sm text-muted underline">
          Photo credits
        </Link>
      </footer>
    </div>
  );
}

async function SavedProfile() {
  return (
    <ProfileForm profile={await readAsUser<SavedProfile>("/api/profile")} />
  );
}

async function SavedAccess() {
  const { active } = await readAsUser<{ active: boolean }>("/api/tokens/mcp");
  return <AssistantAccess initiallyActive={active} />;
}

function Loading() {
  return <p className="text-muted">Loading…</p>;
}

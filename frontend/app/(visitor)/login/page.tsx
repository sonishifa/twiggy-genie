import type { Metadata } from "next";
import Link from "next/link";
import { LoginForm } from "@/components/LoginForm";

export const metadata: Metadata = { title: "Log in" };

export default function LoginPage() {
  return (
    <div className="mx-auto max-w-md pt-8">
      <h1 className="mb-8 text-4xl">Log in</h1>
      <LoginForm />
      <p className="mt-6 text-muted">
        New here?{" "}
        <Link href="/signup" className="font-semibold text-leaf underline">
          Create an account
        </Link>
      </p>
    </div>
  );
}

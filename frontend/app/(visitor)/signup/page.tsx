import type { Metadata } from "next";
import Link from "next/link";
import { SignupForm } from "@/components/SignupForm";

export const metadata: Metadata = { title: "Create account" };

export default function SignupPage() {
  return (
    <div className="mx-auto max-w-md pt-8">
      <h1 className="text-4xl">Create your account</h1>
      <p className="mt-3 mb-8 text-muted">
        It takes a few seconds. Then just tell Genie what you want.
      </p>
      <SignupForm />
      <p className="mt-6 text-muted">
        Already have an account?{" "}
        <Link href="/login" className="font-semibold text-leaf underline">
          Log in
        </Link>
      </p>
    </div>
  );
}

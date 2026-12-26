import type { Metadata } from "next";
import { AuthCard } from "@/components/AuthCard";
import { SignupForm } from "@/components/SignupForm";

export const metadata: Metadata = { title: "Create account" };

export default function SignupPage() {
  return (
    <AuthCard
      title="Create your account"
      intro="It takes a few seconds. Then just tell Genie what you want."
      other={{
        question: "Already have an account?",
        href: "/login",
        label: "Log in",
      }}
    >
      <SignupForm />
    </AuthCard>
  );
}

import type { Metadata } from "next";
import { AuthCard } from "@/components/AuthCard";
import { LoginForm } from "@/components/LoginForm";

export const metadata: Metadata = { title: "Log in" };

export default function LoginPage() {
  return (
    <AuthCard
      title="Log in"
      intro="Genie remembers your usual."
      other={{
        question: "New here?",
        href: "/signup",
        label: "Create an account",
      }}
    >
      <LoginForm />
    </AuthCard>
  );
}

import { TextField } from "./ui/Field";

export function CredentialFields({ isNewAccount }: { isNewAccount: boolean }) {
  return (
    <>
      <TextField
        label="Email"
        name="email"
        type="email"
        autoComplete="email"
        required
      />
      <TextField
        label="Password"
        name="password"
        type="password"
        autoComplete={isNewAccount ? "new-password" : "current-password"}
        hint={isNewAccount ? "At least 8 characters." : undefined}
        required
        minLength={8}
        maxLength={128}
      />
    </>
  );
}

import { useRouter } from "next/navigation";
import { type SubmitEvent, useState, useTransition } from "react";
import { ApiError } from "./api";

/** Runs an action and tracks its progress and the error to show. */
export function useAction() {
  const router = useRouter();
  const [error, setError] = useState<string>();
  const [isPending, startTransition] = useTransition();

  function run(action: () => Promise<void>) {
    setError(undefined);
    startTransition(async () => {
      try {
        await action();
      } catch (problem) {
        if (!(problem instanceof ApiError)) throw problem;
        if (problem.code === "UNAUTHENTICATED") router.push("/login");
        else setError(problem.message);
      }
    });
  }

  return { error, isPending, run };
}

/** Runs an action with a form's values, which stay in the form if it fails. */
export function useSubmit(action: (form: FormData) => Promise<void>) {
  const { error, isPending, run } = useAction();

  function onSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    run(() => action(form));
  }

  return { error, isPending, onSubmit };
}

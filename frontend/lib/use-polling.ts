import { useEffect, useEffectEvent } from "react";

const POLL_EVERY = 4000;

/** Runs an action now, then repeats it while the page is open and in view. */
export function usePolling(action: () => void, isActive: boolean) {
  const poll = useEffectEvent(action);

  useEffect(() => {
    if (!isActive) return;
    poll();
    const timer = setInterval(() => {
      if (!document.hidden) poll();
    }, POLL_EVERY);
    return () => clearInterval(timer);
  }, [isActive]);
}

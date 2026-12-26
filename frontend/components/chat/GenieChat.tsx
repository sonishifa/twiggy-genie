"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { isComplete, type SavedProfile } from "@/lib/profile";
import { useAction } from "@/lib/use-action";
import { ErrorMessage } from "../ui/ErrorMessage";
import { ChatRoom } from "./ChatRoom";
import { FirstVisit } from "./FirstVisit";

export function GenieChat() {
  const [profile, setProfile] = useState<SavedProfile>();
  const [firstMessage, setFirstMessage] = useState<string>();
  const { error, run } = useAction();

  // Also runs on returning to the page, as the profile may have changed elsewhere.
  useEffect(() => {
    run(async () => setProfile(await api<SavedProfile>("profile")));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!profile)
    return error ? (
      <ErrorMessage>{error}</ErrorMessage>
    ) : (
      <p className="text-muted">Loading…</p>
    );
  if (!isComplete(profile))
    return (
      <FirstVisit
        profile={profile}
        message={firstMessage}
        onMessage={setFirstMessage}
        onReady={(ready) => {
          setProfile(ready);
          window.scrollTo(0, 0);
        }}
      />
    );
  return (
    <ChatRoom
      profile={profile}
      firstMessage={firstMessage}
      onProfileChange={setProfile}
    />
  );
}

import type { Metadata } from "next";
import { GenieChat } from "@/components/chat/GenieChat";

export const metadata: Metadata = { title: "Chat" };

export default function ChatPage() {
  return (
    <div className="md:h-[calc(100dvh-7.25rem)]">
      <GenieChat />
    </div>
  );
}

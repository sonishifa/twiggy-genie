import type { Metadata } from "next";
import { ChatRoom } from "@/components/chat/ChatRoom";

export const metadata: Metadata = { title: "Chat" };

export default function ChatPage() {
  return (
    <div className="md:h-[calc(100dvh-7.5rem)]">
      <ChatRoom />
    </div>
  );
}

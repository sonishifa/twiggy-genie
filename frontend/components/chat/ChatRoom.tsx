"use client";

import { latestReply } from "@/lib/chat";
import { useChat } from "@/lib/use-chat";
import { CartPanel } from "./CartPanel";
import { Composer } from "./Composer";
import { ConfirmButton } from "./ConfirmButton";
import { Conversation } from "./Conversation";
import { Suggestions } from "./Suggestions";

export function ChatRoom() {
  const {
    chat,
    send,
    cartError,
    isCartBusy,
    changeQuantity,
    syncCart,
    review,
    confirm,
  } = useChat();
  const isBusy = isCartBusy || chat.isReplying;
  const confirmButton = chat.toConfirm && (
    <ConfirmButton
      confirmation={chat.toConfirm}
      isBusy={isBusy}
      onConfirm={confirm}
    />
  );

  return (
    <div className="grid gap-6 md:h-full md:grid-cols-[1fr_20rem] lg:grid-cols-[1fr_24rem]">
      <section
        aria-label="Chat with Genie"
        className="flex h-[calc(100dvh-9.5rem)] min-h-0 flex-col gap-3 md:h-full"
      >
        {chat.entries.length === 0 ? (
          <Suggestions onPick={send} />
        ) : (
          <Conversation chat={chat} onRetry={send} />
        )}
        <div className="md:hidden">{confirmButton}</div>
        <Composer
          isBusy={chat.isReplying}
          latestReply={latestReply(chat)}
          onSend={send}
        />
      </section>
      <CartPanel
        cart={chat.cart}
        error={cartError}
        isBusy={isBusy}
        onChangeQuantity={changeQuantity}
        onSync={syncCart}
        onReview={chat.toConfirm ? undefined : review}
      >
        <div className="hidden md:block">{confirmButton}</div>
      </CartPanel>
    </div>
  );
}

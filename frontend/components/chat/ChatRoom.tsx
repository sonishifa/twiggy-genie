import { latestReply } from "@/lib/chat";
import type { SavedProfile } from "@/lib/profile";
import { useChat } from "@/lib/use-chat";
import { useMoment } from "@/lib/use-moment";
import { DeliverTo } from "../location/DeliverTo";
import { Confetti } from "../scene/Confetti";
import { CartBar } from "./CartBar";
import { CartPanel } from "./CartPanel";
import { Checkout } from "./Checkout";
import { CheckoutCard } from "./CheckoutCard";
import { Composer } from "./Composer";
import { Conversation } from "./Conversation";
import { Hero } from "./Hero";
import { Suggestions } from "./Suggestions";

type ChatRoomProps = {
  profile: SavedProfile;
  firstMessage?: string;
  onProfileChange: (profile: SavedProfile) => void;
};

export function ChatRoom({
  profile,
  firstMessage,
  onProfileChange,
}: ChatRoomProps) {
  const {
    chat,
    send,
    startNewChat,
    cartError,
    isCartBusy,
    changeQuantity,
    loadCart,
    syncCart,
    review,
    confirm,
  } = useChat(firstMessage);
  const isBusy = isCartBusy || chat.isReplying;
  const isNew = chat.entries.length === 0;
  const { moment, tagline } = useMoment(profile.city!, isNew);
  const checkout = chat.toConfirm &&
    chat.cart && {
      confirmation: chat.toConfirm,
      cart: chat.cart,
      address: profile.address!,
      isBusy,
      onConfirm: confirm,
    };

  const cartBar = !checkout && chat.cart?.restaurant && (
    <CartBar cart={chat.cart} />
  );

  return (
    <div className="grid grid-cols-1 gap-6 md:h-full md:grid-cols-[1fr_20rem] lg:grid-cols-[1fr_24rem]">
      {chat.celebrating && <Confetti key={chat.celebrating} />}
      <section
        aria-label="Chat with Genie"
        className={`@container -mx-5 -mt-6 flex min-h-0 flex-col md:mx-0 md:mt-0 md:h-full md:overflow-y-auto md:rounded-3xl md:bg-card md:shadow-lg md:shadow-jamun/10 ${isNew ? "" : "h-[calc(100dvh-7.75rem)]"}`}
      >
        <DeliverTo
          profile={profile}
          hasCart={Boolean(chat.cart?.items.length)}
          isBusy={isBusy}
          onChange={(changed) => {
            onProfileChange(changed);
            loadCart();
          }}
        >
          {!isNew && (
            <button
              disabled={isBusy}
              onClick={startNewChat}
              className="min-h-11 shrink-0 font-semibold text-mango disabled:opacity-60"
            >
              New chat
            </button>
          )}
        </DeliverTo>
        {isNew ? (
          <Hero
            name={profile.name.split(" ")[0]}
            moment={moment}
            tagline={tagline}
          />
        ) : (
          <Conversation chat={chat} onSend={send}>
            {checkout && <CheckoutCard {...checkout} />}
          </Conversation>
        )}
        {!isNew && cartBar}
        <div
          className={`relative px-5 pb-3 md:px-8 ${isNew ? "-mt-7" : "pt-2"}`}
        >
          <Composer
            isBusy={chat.isReplying}
            latestReply={latestReply(chat)}
            onSend={send}
          />
        </div>
        {isNew && cartBar}
        {isNew && (
          <div className="px-5 md:px-8">
            <Suggestions moment={moment} onPick={send} />
          </div>
        )}
      </section>
      <CartPanel
        cart={chat.cart}
        error={cartError}
        isBusy={isBusy}
        onChangeQuantity={changeQuantity}
        onSync={syncCart}
        onReview={chat.toConfirm ? undefined : review}
      >
        {checkout && (
          <div className="hidden md:block">
            <Checkout {...checkout} />
          </div>
        )}
      </CartPanel>
    </div>
  );
}

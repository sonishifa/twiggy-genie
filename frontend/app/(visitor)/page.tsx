import Link from "next/link";
import { Genie } from "@/components/brand/Genie";
import { mangoButton, outlineButton } from "@/components/ui/button";
import { DishPhoto } from "@/components/ui/DishPhoto";

const PHOTOS = ["Pav Bhaji", "Dabeli", "Masala Dosa", "Gulab Jamun"];
const PROMISES = [
  {
    title: "Fits what you eat",
    text: "Veg, non-veg, Jain or egg. Allergic to something? Tell Genie once and those dishes stay out.",
  },
  {
    title: "Nothing without your yes",
    text: "You see the dish, the price and the time before any order is placed.",
  },
  {
    title: "Works in your AI assistant",
    text: "Connect Claude or any assistant that supports MCP and order from there.",
  },
];

export default function HomePage() {
  return (
    <>
      <section className="rounded-b-[2.5rem] bg-jamun text-white">
        <div className="mx-auto grid max-w-6xl gap-10 px-5 pt-8 pb-14 md:grid-cols-2 md:items-center md:pt-12 md:pb-20">
          <div>
            <h1 className="text-6xl leading-none font-extrabold md:text-7xl">
              Bhookh lagi? Just say it.
            </h1>
            <p className="mt-5 max-w-md text-lg">
              Tell Genie what you feel like, in English or Hinglish. It finds
              the dish and orders it only after you say yes.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/signup" className={mangoButton}>
                Create account
              </Link>
              <Link href="/login" className={outlineButton}>
                Log in
              </Link>
            </div>
          </div>
          <div className="relative grid grid-cols-2 gap-3">
            {PHOTOS.map((dish) => (
              <DishPhoto
                key={dish}
                dish={dish}
                sizes="(min-width: 768px) 270px, 45vw"
                className="aspect-4/3 rounded-3xl"
                isFirstView
              />
            ))}
            <span className="absolute top-1/2 left-1/2 grid size-32 -translate-1/2 place-items-center rounded-full bg-jamun">
              <Genie className="h-24" />
            </span>
          </div>
        </div>
      </section>
      <section className="mx-auto grid max-w-6xl gap-10 px-5 py-14 md:grid-cols-2 md:items-center">
        <ExampleChat />
        <ul className="flex flex-col gap-7">
          {PROMISES.map(({ title, text }) => (
            <li key={title}>
              <h2 className="text-2xl">{title}</h2>
              <p className="mt-1 text-lg text-muted">{text}</p>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

function ExampleChat() {
  return (
    <figure className="flex flex-col gap-3 rounded-3xl bg-mist p-5">
      <figcaption className="sr-only">An example conversation</figcaption>
      <p className="max-w-[85%] self-end rounded-2xl rounded-br-md bg-jamun px-4 py-3 text-white">
        kuch teekha 300 ke andar, moongfali nahi
      </p>
      <div className="max-w-[85%] overflow-hidden rounded-2xl rounded-bl-md bg-card">
        <DishPhoto
          dish="Mysore Masala Dosa"
          sizes="(min-width: 768px) 420px, 80vw"
          className="aspect-2/1"
        />
        <p className="px-4 py-3">
          Mysore Masala Dosa, Sweet Corner 85: ₹272, about 19 minutes. Order kar
          doon?
        </p>
      </div>
      <p className="self-end rounded-2xl rounded-br-md bg-jamun px-4 py-3 text-white">
        haan kar do
      </p>
      <p className="self-start rounded-2xl rounded-bl-md bg-mango px-4 py-3 font-semibold">
        Order placed
      </p>
    </figure>
  );
}

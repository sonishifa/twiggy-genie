import Link from "next/link";
import { primaryButton, secondaryButton } from "@/components/ui/button";

export default function HomePage() {
  return (
    <div className="grid gap-12 pt-8 md:grid-cols-2 md:items-center md:pt-20">
      <div>
        <h1 className="text-5xl leading-none md:text-6xl">
          Say what you feel like eating.
        </h1>
        <p className="mt-5 max-w-md text-lg text-muted">
          Genie finds a dish that fits your diet, allergies and budget, and
          orders it only after you say yes.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link href="/signup" className={primaryButton}>
            Create account
          </Link>
          <Link href="/login" className={secondaryButton}>
            Log in
          </Link>
        </div>
      </div>
      <figure className="flex flex-col gap-3 rounded-3xl bg-mist p-6">
        <figcaption className="sr-only">An example conversation</figcaption>
        <p className="max-w-[85%] self-end rounded-2xl bg-leaf px-4 py-3 text-white">
          Something spicy under ₹300, no peanuts
        </p>
        <p className="max-w-[85%] rounded-2xl bg-paper px-4 py-3">
          Mysore Masala Dosa from Sweet Corner 85: ₹272, in about 19 minutes.
          Shall I order it?
        </p>
        <p className="self-end rounded-2xl bg-leaf px-4 py-3 text-white">
          haan kar do
        </p>
        <p className="self-start rounded-2xl bg-mango px-4 py-3 font-semibold">
          Order placed
        </p>
      </figure>
    </div>
  );
}

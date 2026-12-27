import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Genie } from "@/components/brand/Genie";
import { DishCollection } from "@/components/foodie/DishCollection";
import { FoodieCard } from "@/components/foodie/FoodieCard";
import { RefreshOnUpdate } from "@/components/orders/RefreshOnUpdate";
import { mangoButton } from "@/components/ui/button";
import { card } from "@/components/ui/card";
import type { components } from "@/lib/api-types";
import type { SavedProfile } from "@/lib/profile";
import { readAsUser } from "@/lib/session";

type Foodie = components["schemas"]["Foodie"];

export const metadata: Metadata = { title: "Foodie" };

export default function FoodiePage() {
  return (
    <div className="grid gap-6 md:grid-cols-[22rem_1fr] md:items-start">
      <RefreshOnUpdate />
      <Suspense fallback={<p className="text-muted">Loading…</p>}>
        <SavedFoodie />
      </Suspense>
    </div>
  );
}

async function SavedFoodie() {
  const [{ title, dishes }, { name }] = await Promise.all([
    readAsUser<Foodie>("/api/foodie"),
    readAsUser<SavedProfile>("/api/profile"),
  ]);
  const tried = dishes.filter((dish) => dish.times_ordered > 0);
  return (
    <>
      <section>
        <h1 className="mb-4 text-3xl">Your foodie card</h1>
        {title ? (
          <FoodieCard
            name={name.split(" ")[0]}
            title={title}
            dishes={tried.slice(0, 3).map((dish) => dish.name)}
            tried={tried.length}
          />
        ) : (
          <NoCardYet />
        )}
      </section>
      <section className={`${card} sm:p-7`}>
        <h2 className="text-3xl">Dish collection</h2>
        <p className="mt-1 mb-5 text-muted">
          Each new dish that is delivered to you gets its colours. Only dishes
          that fit your diet and allergies are here.
        </p>
        <DishCollection dishes={dishes} />
      </section>
    </>
  );
}

function NoCardYet() {
  return (
    <div className="flex flex-col items-center gap-4 rounded-3xl bg-jamun p-8 text-center text-white">
      <Genie className="h-32 animate-float" />
      <p className="text-lg">
        Paneer Premi, Dosa Dost or Biryani Boss? Your first delivery decides.
      </p>
      <Link href="/chat" className={mangoButton}>
        Order something
      </Link>
    </div>
  );
}

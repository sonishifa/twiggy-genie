"use client";

import { useEffect, useState } from "react";
import { drawFoodieCard, type FoodieCardText } from "@/lib/foodie-card";
import { useAction } from "@/lib/use-action";
import { primaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";

const FILE_NAME = "my-foodie-card.png";

type Picture = { blob: Blob; url: string };

export function FoodieCard(card: FoodieCardText) {
  const [picture, setPicture] = useState<Picture>();
  const [hasFailed, setHasFailed] = useState(false);
  const { error, isPending, run } = useAction();
  const content = JSON.stringify(card);

  useEffect(() => {
    let isCurrent = true;
    drawFoodieCard(JSON.parse(content)).then(
      (blob) => {
        if (isCurrent) setPicture({ blob, url: URL.createObjectURL(blob) });
      },
      () => setHasFailed(true),
    );
    return () => {
      isCurrent = false;
    };
  }, [content]);

  useEffect(() => () => URL.revokeObjectURL(picture?.url ?? ""), [picture]);

  if (hasFailed)
    return (
      <p className="rounded-3xl bg-jamun p-8 text-center text-3xl font-bold text-mango">
        {card.title}
      </p>
    );
  return (
    <div className="flex flex-col gap-4">
      {picture ? (
        // eslint-disable-next-line @next/next/no-img-element -- drawn in the browser
        <img
          src={picture.url}
          alt={`${card.name} is a ${card.title}`}
          className="w-full animate-pop rounded-3xl shadow-lg shadow-jamun/20"
        />
      ) : (
        <div className="aspect-4/5 animate-pulse rounded-3xl bg-mist" />
      )}
      <button
        className={primaryButton}
        disabled={isPending || !picture}
        onClick={() => run(() => share(picture!))}
      >
        Share card
      </button>
      <ErrorMessage>{error}</ErrorMessage>
    </div>
  );
}

/** Opens the phone's share menu, or downloads the card where there is none. */
async function share({ blob, url }: Picture) {
  const files = [new File([blob], FILE_NAME, { type: blob.type })];
  if (navigator.canShare?.({ files })) {
    // Closing the menu without sharing is reported as an error, but is fine.
    await navigator.share({ files }).catch(() => undefined);
    return;
  }
  const link = document.createElement("a");
  link.href = url;
  link.download = FILE_NAME;
  link.click();
}

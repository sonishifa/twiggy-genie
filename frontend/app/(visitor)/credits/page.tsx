import type { Metadata } from "next";
import { DishPhoto } from "@/components/ui/DishPhoto";
import credits from "@/lib/photo-credits.json";

export const metadata: Metadata = { title: "Photo credits" };

export default function CreditsPage() {
  return (
    <div className="mx-auto max-w-6xl px-5 pt-8 pb-10">
      <h1 className="text-4xl">Photo credits</h1>
      <p className="mt-2 mb-8 max-w-2xl text-muted">
        These photos show each kind of dish, not a restaurant&apos;s own plate.
        They come from Wikimedia Commons and were resized and cropped. Thank you
        to everyone who shared them.
      </p>
      <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {Object.entries(credits).map(([slug, photo]) => (
          <li key={slug} className="flex items-center gap-3">
            <DishPhoto
              dish={slug}
              sizes="80px"
              className="size-20 rounded-2xl"
            />
            <p className="min-w-0 text-sm wrap-anywhere">
              <a href={photo.source} className="font-semibold underline">
                {photo.title}
              </a>
              <br />
              {photo.author},{" "}
              {photo.licenseUrl ? (
                <a href={photo.licenseUrl} className="underline">
                  {photo.license}
                </a>
              ) : (
                photo.license
              )}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}

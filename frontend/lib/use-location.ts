import { useEffect, useState } from "react";
import { api, ApiError } from "./api";
import type { Point } from "./delivery";
import type { SavedProfile } from "./profile";
import { useAction } from "./use-action";

export type Place = Pick<SavedProfile, "address" | "city" | "lat" | "lng">;

type FoundPlace = { address: string | null; city: string };

const PROBLEMS: Record<number, string> = {
  1: "Allow location in your browser, or choose your city below.",
  2: "Your location can't be found. Choose your city below.",
  3: "Finding your location took too long. Choose your city below.",
};

/** The place in a location form, whichever way it is chosen. */
export function useLocation(initial: Place) {
  const [place, setPlace] = useState(initial);
  const [cities, setCities] = useState<Record<string, Point>>({});
  const { error, isPending, run } = useAction();

  useEffect(() => {
    run(async () => setCities(await api<Record<string, Point>>("cities")));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function goTo([lat, lng]: Point) {
    const found = await api<FoundPlace>(`places?lat=${lat}&lng=${lng}`);
    setPlace({ lat, lng, city: found.city, address: found.address ?? "" });
  }

  return {
    place,
    error,
    isPending,
    movePin: (point: Point) => run(() => goTo(point)),
    useCurrentPosition: () => run(async () => goTo(await currentPosition())),
    chooseCity: (city: string) => {
      const [lat, lng] = cities[city] ?? [null, null];
      setPlace({ city, lat, lng, address: "" });
    },
    setAddress: (address: string) => setPlace({ ...place, address }),
  };
}

function currentPosition() {
  return new Promise<Point>((resolve, reject) =>
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => resolve([coords.latitude, coords.longitude]),
      ({ code }) => reject(new ApiError("NO_POSITION", PROBLEMS[code])),
      { timeout: 10_000 },
    ),
  );
}

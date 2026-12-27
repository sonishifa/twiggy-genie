import { useEffect, useState } from "react";
import { api } from "./api";
import { type Moment, pickLine } from "./moment";

const LAST_LINE_KEY = "twiggy-tagline";
const PLAIN_LINE = "Batao, aaj kya khaoge?";

type Scene = { city: string; moment?: Moment; tagline: string };

/** What suits a city right now, with a new line from Genie on every visit. */
export function useMoment(city: string, isShown: boolean): Partial<Scene> {
  const [scene, setScene] = useState<Scene>();

  useEffect(() => {
    if (!isShown) return;
    let isCurrent = true;
    const show = (moment?: Moment) => {
      if (!isCurrent) return;
      const last = localStorage.getItem(LAST_LINE_KEY);
      const lines = moment?.taglines ?? [];
      const tagline = pickLine(lines, last, Math.random()) ?? PLAIN_LINE;
      localStorage.setItem(LAST_LINE_KEY, tagline);
      setScene({ city, moment, tagline });
    };
    // Optional, so the page works the same without it.
    api<Moment>("suggestions").then(show, () => show());
    return () => {
      isCurrent = false;
    };
  }, [city, isShown]);

  return scene?.city === city ? scene : {};
}

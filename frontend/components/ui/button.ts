const BASE =
  "inline-flex min-h-12 items-center justify-center rounded-full px-6 font-semibold transition-colors disabled:cursor-wait disabled:opacity-60";

export const primaryButton = `${BASE} bg-jamun text-white hover:bg-jamun-dark`;
export const secondaryButton = `${BASE} border border-line bg-card hover:bg-mist`;
/** The one thing to do next, such as placing an order. */
export const mangoButton = `${BASE} bg-mango text-ink hover:bg-mango-dark`;
/** For use on the purple background. */
export const outlineButton = `${BASE} border-2 border-white text-white hover:bg-jamun-dark`;

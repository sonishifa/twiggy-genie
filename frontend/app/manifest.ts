import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Twiggy Genie",
    short_name: "Twiggy",
    description: "Order food by saying what you feel like.",
    start_url: "/chat",
    display: "standalone",
    background_color: "#fdf7fc",
    theme_color: "#5a1a66",
    icons: [
      { src: "/icon.svg", sizes: "any", type: "image/svg+xml" },
      { src: "/apple-icon.png", sizes: "180x180", type: "image/png" },
    ],
  };
}

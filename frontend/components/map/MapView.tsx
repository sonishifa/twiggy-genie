"use client";

import "leaflet/dist/leaflet.css";
import { type LatLngBoundsExpression, type Map, map, tileLayer } from "leaflet";
import { type ReactNode, useEffect, useRef, useState } from "react";

type MapViewProps = {
  label: string;
  className: string;
  /** The area to show. The map moves there whenever it changes. */
  bounds: LatLngBoundsExpression;
  children: (map: Map) => ReactNode;
};

/** Leaflet needs a browser, so load anything using this without server rendering. */
export function MapView({ label, className, bounds, children }: MapViewProps) {
  const container = useRef<HTMLDivElement>(null);
  const [view, setView] = useState<Map>();

  useEffect(() => {
    const created = map(container.current!, { scrollWheelZoom: false });
    created.attributionControl.setPrefix(false).setPosition("topright");
    tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(created);
    setView(created);
    return () => {
      created.remove();
      setView(undefined);
    };
  }, []);

  const area = JSON.stringify(bounds);
  useEffect(() => {
    view?.fitBounds(JSON.parse(area), { padding: [48, 48], maxZoom: 16 });
  }, [view, area]);

  return (
    <div role="region" aria-label={label} className={`isolate ${className}`}>
      <div ref={container} className="size-full" />
      {view && children(view)}
    </div>
  );
}

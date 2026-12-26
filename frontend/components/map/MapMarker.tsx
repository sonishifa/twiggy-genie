import { divIcon, type Map, type Marker, marker } from "leaflet";
import {
  type ReactNode,
  useEffect,
  useEffectEvent,
  useRef,
  useState,
} from "react";
import { createPortal } from "react-dom";
import type { Point } from "@/lib/delivery";

type MapMarkerProps = {
  map: Map;
  point: Point;
  size: number;
  label: string;
  /** Points at the place with its bottom edge instead of covering it. */
  isPin?: boolean;
  onMove?: (point: Point) => void;
  children: ReactNode;
};

export function MapMarker({
  map,
  point: [lat, lng],
  size,
  label,
  isPin = false,
  onMove,
  children,
}: MapMarkerProps) {
  const [element] = useState(() => document.createElement("div"));
  const added = useRef<Marker>(undefined);
  const isMovable = onMove !== undefined;
  const move = useEffectEvent((point: Point) => onMove?.(point));

  useEffect(() => {
    const created = marker([0, 0], {
      draggable: isMovable,
      keyboard: isMovable,
      title: label,
      alt: label,
      icon: divIcon({
        html: element,
        className: "",
        iconSize: [size, size],
        iconAnchor: [size / 2, isPin ? size : size / 2],
      }),
    });
    created.on("dragend", () => {
      const { lat, lng } = created.getLatLng();
      move([lat, lng]);
    });
    added.current = created.addTo(map);
    return () => {
      created.remove();
    };
  }, [map, element, size, label, isPin, isMovable]);

  useEffect(() => {
    added.current?.setLatLng([lat, lng]);
  }, [map, element, size, label, isPin, isMovable, lat, lng]);

  return createPortal(children, element);
}

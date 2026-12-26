"use client";

import type { Map } from "leaflet";
import { useEffect, useEffectEvent } from "react";
import type { Point } from "@/lib/delivery";
import { MapMarker } from "../map/MapMarker";
import { MapView } from "../map/MapView";
import { Icon } from "../ui/Icon";

type PinMapProps = { point: Point; onMove: (point: Point) => void };

export default function PinMap({ point, onMove }: PinMapProps) {
  return (
    <MapView
      label="Delivery location on a map"
      className="h-52 overflow-hidden rounded-2xl"
      bounds={[point, point]}
    >
      {(map) => (
        <>
          <MoveOnTap map={map} onMove={onMove} />
          <MapMarker
            map={map}
            point={point}
            size={48}
            label="Drag me to your door"
            isPin
            onMove={onMove}
          >
            <Icon
              name="pin"
              className="size-12 fill-mango text-jamun drop-shadow-md"
            />
          </MapMarker>
        </>
      )}
    </MapView>
  );
}

function MoveOnTap({
  map,
  onMove,
}: {
  map: Map;
  onMove: PinMapProps["onMove"];
}) {
  const move = useEffectEvent(onMove);
  useEffect(() => {
    map.on("click", ({ latlng: { lat, lng } }) => move([lat, lng]));
    return () => {
      map.off("click");
    };
  }, [map]);
  return null;
}

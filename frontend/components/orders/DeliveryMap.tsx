"use client";

import { type Map, polyline } from "leaflet";
import { useEffect } from "react";
import { type Delivery, type Point, pointAlong } from "@/lib/delivery";
import { MapMarker } from "../map/MapMarker";
import { MapView } from "../map/MapView";
import { DishPhoto } from "../ui/DishPhoto";
import { Icon } from "../ui/Icon";
import { Rider } from "./Rider";

type DeliveryMapProps = {
  delivery: Delivery;
  /** How much of the route is done, once there is a rider. */
  ridden?: number;
};

export default function DeliveryMap({ delivery, ridden }: DeliveryMapProps) {
  const { restaurant, destination, route, order } = delivery;
  return (
    <MapView label="Map of your delivery" className="size-full" bounds={route}>
      {(map) => (
        <>
          <Route map={map} route={route} />
          <MapMarker
            map={map}
            point={restaurant}
            size={48}
            label={order.restaurant_name}
          >
            <DishPhoto
              dish={order.items[0].name}
              sizes="48px"
              className="size-12 rounded-full border-4 border-white shadow-md"
            />
          </MapMarker>
          <MapMarker
            map={map}
            point={destination}
            size={48}
            label="Your address"
          >
            <span className="grid size-12 place-items-center rounded-full border-4 border-white bg-mango text-ink shadow-md">
              <Icon name="home" />
            </span>
          </MapMarker>
          {ridden !== undefined && (
            <MapMarker
              map={map}
              point={pointAlong(route, ridden)}
              size={72}
              label="Your rider"
            >
              <Rider className="size-18 drop-shadow-md" />
            </MapMarker>
          )}
        </>
      )}
    </MapView>
  );
}

function Route({ map, route }: { map: Map; route: Point[] }) {
  useEffect(() => {
    const line = polyline(route, {
      className: "stroke-jamun",
      weight: 6,
    }).addTo(map);
    return () => {
      line.remove();
    };
  }, [map, route]);
  return null;
}

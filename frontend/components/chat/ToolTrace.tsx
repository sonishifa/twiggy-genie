import type { ToolEntry } from "@/lib/chat";

const LABELS: Record<string, string> = {
  search_restaurants: "Searching restaurants",
  get_menu: "Reading the menu",
  add_to_cart: "Adding to cart",
  update_cart_item: "Changing the cart",
  view_cart: "Checking the cart",
  preview_order: "Preparing the order",
  place_order: "Placing the order",
  track_order: "Checking the order",
  get_past_orders: "Looking at past orders",
  cancel_order: "Cancelling the order",
};

/** One step Genie took, which opens to show exactly what was sent and returned. */
export function ToolTrace({ entry: { call, outcome } }: { entry: ToolEntry }) {
  return (
    <details className="max-w-full text-sm text-muted">
      <summary className="min-h-6 cursor-pointer">
        {LABELS[call.name] ?? call.name}
        {outcome && ` · ${outcome.seconds.toFixed(1)} s`}
        {outcome?.is_error && (
          <span className="font-semibold text-chilli"> · refused</span>
        )}
      </summary>
      <div className="mt-2 flex flex-col gap-2 rounded-lg bg-mist p-3">
        <Json
          title={call.name}
          text={JSON.stringify(call.arguments, null, 2)}
        />
        {outcome && <Json title="Result" text={indent(outcome.result)} />}
      </div>
    </details>
  );
}

function Json({ title, text }: { title: string; text: string }) {
  return (
    <div>
      <p className="font-semibold">{title}</p>
      <pre className="max-h-60 overflow-auto text-xs">{text}</pre>
    </div>
  );
}

function indent(json: string) {
  try {
    return JSON.stringify(JSON.parse(json), null, 2);
  } catch {
    return json;
  }
}

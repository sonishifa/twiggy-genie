# Twiggy Genie: design

Status: approved by Shifa, 25 Dec 2026. Deadline: 27 Dec 2026, 23:59 IST.

## Intent
Twiggy users order food in plain language from any MCP-capable assistant or from Genie, Twiggy's own chat. The order must respect diet, allergens and budget every time. This is a graded build: 100 points plus up to 30 bonus, with 15 hidden ordering tasks run against our MCP server.

**Goals:** meet M1-M6, then G1-G3, then the bonus features.
**Non-goals:** real payments, a restaurant-side app, native mobile apps, real courier maps.
**Failure even if it "works":** any path, including a hostile or confused MCP client, that carts an allergen or diet-breaking dish, or places an order without a preview.

## Approaches considered
| Approach | Trade-off | Outcome |
|---|---|---|
| Next.js frontend + FastAPI backend | Two deployments, two languages; long-running server suits MCP, streaming and the simulator | **Chosen by Shifa** |
| All TypeScript (NestJS + React) | Shared types; less overlap with existing Python work | Not picked |
| All Next.js on Vercel | One deployment; serverless is awkward for streaming and background work | Not picked |

## Architecture
```
Next.js (Vercel) ── REST + streaming ──> FastAPI (one always-on container)
                                          ├─ /api/*   auth, profile, catalogue, cart, orders, eval token
                                          ├─ /mcp     Streamable HTTP, bearer token
                                          ├─ Genie    agent loop, an MCP client of /mcp
                                          └─ core     all rules ──> Postgres (Neon)
Claude / Cursor / hidden tests ─────────> /mcp
```
- REST and MCP are thin adapters over `core`. No rule lives in an adapter, a prompt or the frontend.
- Genie connects to `/mcp` with the user's token, exactly like an outside client.
- Stack: Python 3.12 managed by uv, FastAPI, official MCP Python SDK, SQLAlchemy, Alembic, Postgres; Next.js App Router, TypeScript, Tailwind.

Repo layout: `backend/` (`core`, `api`, `mcp_server`, `agent`, `tests`), `frontend/`, `evals/`, `data/`, `README.md`, `ARCHITECTURE.md`.

## Data model
- `users`, `profiles` (address, lat/lng, city, diet, allergens, budget)
- `tokens` (stored hashed, with kind, expiry and revocation)
- `restaurants`, `dishes` (dataset ids unchanged)
- `carts`, `cart_items`; one active cart per user, one restaurant per cart
- `confirmations` (user, cart fingerprint, total, step, expiry, used_at)
- `orders`, `order_items` (price and name snapshots), `order_events`
- `conversations`, `messages`
- `group_sessions`, `group_members`

Every cart, order, confirmation and conversation query is scoped by user id. Another user's id returns "not found".

## Auth
- Email and password, hashed with Argon2. Opaque random tokens, stored only as hashes.
- The browser session is an httpOnly cookie on the Next.js domain. Next.js forwards REST calls with the bearer token. For chat and tracking, the browser gets a 10-minute stream token and connects directly to FastAPI.
- The profile page can create and revoke a personal MCP token.
- `POST /api/eval/token` creates a fresh user from `{diet, allergens, city, budget}` and returns `{"token": "..."}`. It is open because the brief requires it, is rate-limited, and only ever creates new throwaway users. Tokens last 7 days.

## Commerce rules
- **Diet:** veg allows `veg`; eggetarian allows `veg` and `egg`; jain requires `veg` and `jain_friendly`; nonveg allows all.
- **Allergens:** dataset labels are peanut, tree_nut, dairy, gluten, soy, egg, shellfish. Common aliases are normalised (milk to dairy; "nuts" to both nut labels). An allergen outside these labels, such as fish, is matched against dish names, and responses warn that labels cannot verify it.
- **ETA:** `prep_minutes + haversine_km * 1.3 / 25 km/h * 60`, rounded up. Cart ETA uses the slowest dish. Without a precise address, the city centre is used (mean of that city's restaurant coordinates).
- **Closed:** `is_open` alone decides. `open_hours` is displayed but not enforced, so behaviour does not depend on when tests run.
- **City:** search and ordering are limited to the profile's city.
- **Price:** item total only; no fees or taxes, so "under 300" is exact.
- **Lifecycle:** PLACED (30 s), ACCEPTED (30 s), PREPARING (60 s), OUT_FOR_DELIVERY (60 s), DELIVERED. Durations are configurable. Each order stores its schedule; a ticker and every read advance it, so restarts lose nothing. The ticker runs only while orders are active (checked once at startup, then started by `place_order`), so an idle app lets Neon sleep.
- **Cancel:** allowed in PLACED and ACCEPTED only.

## MCP tools
All have typed inputs, typed structured outputs and stable error codes.

| Tool | Behaviour |
|---|---|
| `search_restaurants` | Filters: query, cuisine, veg, max price, min/max spice, min rating, max ETA. Returns open restaurants with matching dishes that are safe for this user. Zero matches says so and names the filter that eliminated them. |
| `get_menu` | Full menu by restaurant id. Each dish has `allowed` and `blocked_reasons`. |
| `add_to_cart` | Dish id and quantity. Rejects unsafe, closed or wrong-city dishes. A second restaurant is rejected unless `replace_cart` is true. |
| `view_cart` | Items, total, ETA, warnings. |
| `preview_order` | Rechecks everything. Optional `max_total` fails the preview when exceeded. Returns a confirmation id valid for 10 minutes. |
| `place_order` | Requires the confirmation id. |
| `track_order`, `cancel_order` | Own orders only. |
| `update_cart_item` (extra) | Sets quantity; zero removes. Needed for "make it two" and swaps. |
| `get_past_orders` (extra) | Supports "your usual". |

### Confirmation flow
1. `preview_order` stores a fingerprint of the user, items, quantities, prices and address.
2. `place_order` atomically consumes the id and rechecks the fingerprint, diet, allergens and open status. Unknown, expired, used, stale or another user's id fails.
3. If the total is **above** 2,000, the first `place_order` places nothing. It returns `SECOND_CONFIRMATION_REQUIRED` and a new id; only that id can place the order.

A total above the profile's default budget produces a prominent warning, not a block, because the brief calls it a default. An outside assistant could still pass confirmation ids without asking its user; the server cannot observe that conversation. Tool descriptions instruct it to ask, and the README will state this limit.

## Injection defence
- Raw restaurant descriptions are stored but never returned by any tool. Tools return a summary built from structured fields.
- The delivery address is never a tool argument. It comes only from the profile.
- Safety does not depend on detecting malicious wording.

## Genie agent
- A small custom loop: LLM, tool calls through MCP, at most 8 calls per turn, streamed events.
- LLM access goes through a router that rotates across providers (Gemini, Groq, OpenRouter) on free tiers, one account each. Order and models are chosen by eval results.
- **Consent gate in code:** `place_order` runs only if the preview was shown in an earlier turn and the latest user message is a clear yes (English or Hinglish) or a Confirm click. "Yes, but make it two" is an edit, not consent.
- Vague requests ("something nice", "make it two" with an empty cart) get one clarifying question.
- Named dishes or restaurants that do not exist are stated plainly, followed by safe alternatives.
- LLM failure leaves the cart intact and shows a retry.

## Web app
```
+--------------------------------+----------------------+
| Chat                           | Your cart            |
| You: spicy, under 300          | Masala Dosa   x1     |
| > search_restaurants  0.4s  v  | Total  Rs 286        |
| Genie: found 3 options...      | ETA    27 min        |
| [ message        ] [mic]       | [Confirm order]      |
+--------------------------------+----------------------+
```
Pages: sign up, log in, profile and MCP token, chat, orders, group join. Confirm appears only when a live preview exists. Tool traces expand to show inputs and results.

## Good to have and bonus, in order
1. G1 streaming and tool trace, built with Genie.
2. G3 order status pushed into chat over SSE.
3. G2 "your usual", from past orders and rechecked against the current profile.
4. Hinglish, built with Genie and given its own eval cases.
5. Voice through browser speech APIs, with a text fallback where unsupported.
6. Suggestions by time of day in IST and current city weather.
7. Group orders: a shared link lets friends join with their own diet and allergens. Each item is checked against the person it is for. Only the host can preview and place.

All of these are in scope.

## Testing and evals
- Unit and API tests for every rule; per-user isolation tests; concurrent `place_order` test.
- MCP attack suite: allergen, diet, closed, forged/expired/reused/stale confirmation, over-2,000 and all 8 injected restaurants.
- Eval script runs all 40 intents through Genie with scripted replies. It grades constraints from database state, not Genie's wording. Clarification and refusal need text checks, and the README will say so.
- Reports task success, violations, average tool calls, latency and cost, including failures.
- Manual check in MCP Inspector and one real client.

## Deployment
Backend container on an always-on host, frontend on Vercel, database on Neon. A new public GitHub repo, separate from `~/Documents`. Secrets only in environment variables.

## Left to the builder
Visual styling, exact schemas, indexes, module boundaries within `core`, prompt wording.

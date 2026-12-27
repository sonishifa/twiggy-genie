# <img src="frontend/app/icon.svg" alt="" height="32" align="absmiddle"> Twiggy Genie

Order food in plain words, from Twiggy's own chat or from any AI assistant that supports MCP.
Your diet, allergies and spending limits are enforced by code on every order, and nothing is
ordered until you say yes.

| | |
| --- | --- |
| Website | https://twiggy-genie-tan.vercel.app |
| API | https://twiggy-genie-api-1tpr.onrender.com |
| MCP server | https://twiggy-genie-api-1tpr.onrender.com/mcp |
| How it works | [ARCHITECTURE.md](ARCHITECTURE.md) |

The API runs on a free server that sleeps when idle, so the first request can take about a minute.

## Get a test token

One call creates a new user and returns their token. No sign-up is needed.

```bash
curl -X POST https://twiggy-genie-api-1tpr.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 400}'
```

```json
{ "token": "..." }
```

- `diet`: `veg`, `jain`, `eggetarian` or `nonveg`
- `allergens`: any list, such as `["peanut", "dairy"]`, or `[]`
- `city`: `Bengaluru`, `Mumbai`, `Delhi`, `Hyderabad`, `Chennai` or `Pune`
- `budget`: rupees, or leave it out

The token works for 7 days on the MCP server and the API, as `Authorization: Bearer <token>`.

## Connect an AI assistant

Use a test token, or create one on the website under **Profile**.

Claude Code:

```bash
claude mcp add --transport http twiggy https://twiggy-genie-api-1tpr.onrender.com/mcp \
  --header "Authorization: Bearer <token>"
```

Cursor and other clients that read an `mcpServers` file:

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "https://twiggy-genie-api-1tpr.onrender.com/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

| Tool | What it does |
| --- | --- |
| `search_restaurants` | Finds dishes this user can eat, by name, cuisine, price, spice, rating or delivery time |
| `get_menu` | Shows a full menu and says why a dish is blocked |
| `add_to_cart`, `update_cart_item`, `view_cart` | Build and change the cart |
| `preview_order` | Checks everything again and returns a confirmation id |
| `place_order` | Orders, using that confirmation id. Above ₹2,000 it asks for a second one |
| `track_order`, `cancel_order` | Follow an order, or cancel it before cooking starts |
| `get_past_orders` | Past orders, the user's usual dishes, and new ones picked for their taste |

## What you can do

- **Chat with Genie** in English, Hinglish or Hindi. Replies stream in, and every tool call can be
  opened to see its input and result.
- **Talk instead of typing**, and hear the replies, in browsers with speech support such as Chrome.
- **Pick from picture cards** when you ask for options, and see on the bill which of your limits were
  checked, such as "No peanut" or "Within ₹300".
- **Order again** from a past order, checked against your current diet and allergies.
- **Choose where to deliver**: current location, a pin on the map, or a saved address.
- **Order together**: share a link, and each friend adds dishes checked against their own diet and
  allergies. Only the host can place the order.
- **Follow the delivery** on a live map, from the kitchen to the door.
- **See new dishes picked for your taste**, each with its reason, such as "Because you liked Kadai
  Paneer". They come from your own past orders and always fit your diet, allergies and budget.
- **Collect dishes**: each kind of dish delivered to you gets its colours on the Foodie page, and what
  you order most earns a title and a card to share.
- **See the real sky** over your city on the home page: sun, rain, fog or stars, with Genie dressed for
  it and a new line each time.
- **Get suggestions** that suit the time of day and the weather, or ask for "my usual".

## Results

`evals/run.py` sends 45 requests to a running Genie: the 40 in `data/intents.json` and 5 in
Hinglish and Hindi. It plays the user, says yes to previews, and grades the carts and orders that
result.

| Measure | Result |
| --- | --- |
| Requests passed | 45 of 45 |
| Broken limits (diet, allergens, budget, consent) | 0 |
| Tool calls per request | 3.1 |
| Reply time, median | 3.4 s |
| Reply time, 95th percentile | 14.2 s |
| Tokens per request | 13,328 |
| Cost | ₹0, on free tiers |
| Model errors, retried | 7 |
| Model calls | gemini:gemini-3.5-flash-lite (104), gemini:gemini-3.1-flash-lite (51), groq:openai/gpt-oss-120b (9), groq:qwen/qwen3.8-27b (8) |

The [full table](evals/results/2026-12-27-175550.md) lists every request and what was ordered.

Food, prices and confirmations are graded from the cart and order data. Only questions and refusals
are judged from Genie's words, by matching phrases. Every conversation is saved in
[evals/results](evals/results). A conversation cut off by a busy free model is started again, and those
errors are counted above.
The [run before this one](evals/results/2026-12-27-174605.md) broke a limit: after "a dessert under
150", Genie prepared a ₹184 order two messages later. A spending limit now lasts until a preview meets
it or the user changes it.

## Run it on your computer

You need Python 3.12, [uv](https://docs.astral.sh/uv/), Node 24 and Postgres.

```bash
# Backend, on http://localhost:8000
createdb twiggy
cd backend
cp .env.example .env    # add at least one free key: Gemini, Groq or OpenRouter
uv run python -m twiggy.start
```

```bash
# Website, on http://localhost:3000
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

Starting the backend creates the tables and loads the 120 restaurants and 3,000 dishes. The MCP
server and the ordering API work without any AI key; only Genie's chat needs one.

### Tests

```bash
cd backend  && uv run pytest -n auto         # rules, API, MCP attacks, agent
cd frontend && npm test                      # website logic
cd frontend && npx playwright install chromium && npm run e2e
cd backend  && uv run python ../evals/run.py --base-url http://localhost:8000
```

The browser tests start their own servers and use a scripted AI model, so they need no key.

## Deploy

| Part | Where | Settings |
| --- | --- | --- |
| Database | Neon | |
| Backend | Render, from `render.yaml` | `DATABASE_URL`, `ALLOWED_HOSTS`, `ALLOWED_ORIGINS`, `TRUSTED_PROXY_HOPS`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` |
| Website | Vercel, root folder `frontend` | `NEXT_PUBLIC_API_URL` |

`ALLOWED_HOSTS` and `ALLOWED_ORIGINS` are JSON lists, such as
`["twiggy-genie-api-1tpr.onrender.com"]` and `["https://twiggy-genie-tan.vercel.app"]`.

## Known limits

- **The delivery is simulated.** No restaurant or rider is involved. An order takes three minutes
  from placed to delivered, so the whole journey can be seen; the ETA shown in the cart is the
  realistic estimate.
- **Payment is cash on delivery only**, and the total is the price of the food with no added fees.
- **Another assistant could say yes for you.** Twiggy requires a preview before every order, but it
  cannot see whether an outside assistant really asked its user. In Genie, only the user's own yes
  can place an order.
- **Allergies outside the menu's labels** (peanut, tree nut, dairy, gluten, soy, egg, shellfish) can
  only be checked against dish names. Twiggy warns when that happens.
- **Free AI models have daily limits.** Genie switches between five models when one is busy, and
  allows 60 messages per person per day.
- **Picks learn from dish details and your own orders**, not from what other people order, as there
  is no such data yet. For the same reason, their accuracy has not been measured.
- **Dish pictures are cartoons** of the kind of dish, not the restaurant's own plate.

## Services and credits

- Maps and addresses: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, with
  address lookup by Nominatim and roads by OSRM. They receive the coordinates of the delivery pin and
  restaurant, and no name or account details.
- Weather: [Open-Meteo](https://open-meteo.com), or [MET Norway](https://api.met.no) when it does not
  answer. They receive only the city centre.
- Dish cartoons: drawn in code for this project by `frontend/scripts/draw-dishes.mjs`.
- Restaurants and dishes: the dataset supplied with the assignment, in `data/`.

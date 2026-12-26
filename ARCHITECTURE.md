# Architecture

One idea shapes the system: **an AI model may choose food, but only code decides whether it can be
ordered.** Every rule lives in one place, `backend/twiggy/core`, and every way in goes through it.

```mermaid
flowchart LR
    Browser["Website<br/>Next.js on Vercel"]
    Assistant["Claude, Cursor,<br/>any MCP client"]
    subgraph Backend["Backend: one FastAPI process"]
        API["api/<br/>REST and live updates"]
        Genie["agent/<br/>Genie"]
        MCP["mcp_server/<br/>10 tools"]
        Core["core/<br/>all the rules"]
    end
    Models["Gemini, Groq,<br/>OpenRouter"]
    DB[("Postgres")]

    Browser --> API
    API --> Core
    API -- chat --> Genie
    Genie -- "MCP, with the user's token" --> MCP
    Genie --> Models
    Assistant -- "MCP, with the user's token" --> MCP
    MCP --> Core
    Core --> DB
```

Genie has no private access. It connects to `/mcp` over HTTP like any outside assistant, so what is
tested for one holds for the other.

## How an order is placed

```mermaid
sequenceDiagram
    participant U as User
    participant A as Assistant
    participant T as Twiggy
    A->>T: add_to_cart
    T-->>A: cart, or the reason it was refused
    A->>T: preview_order
    T-->>A: items, total, address, confirmation id
    A->>U: Shall I place it?
    U->>A: yes
    A->>T: place_order(confirmation id)
    alt total is ₹2,000 or less
        T-->>A: PLACED
    else total is above ₹2,000
        T-->>A: SECOND_CONFIRMATION_REQUIRED, new id
        A->>U: Please confirm once more
        U->>A: yes
        A->>T: place_order(new id)
        T-->>A: PLACED
    end
```

A confirmation belongs to one user, lasts 10 minutes and works once. It carries a fingerprint of the
items, quantities, prices and address, so changing any of them makes it useless. Using it is a single
database statement and the cart is locked meanwhile, so two simultaneous calls cannot both order.

## What stops a bad order

| Risk | What prevents it |
| --- | --- |
| A dish that breaks a diet or contains an allergen | Checked when added, when previewed and when placed |
| An allergy or limit mentioned only in chat | Genie reads it from the user's words in code and adds it to the tool calls, even if the model forgets |
| Ordering without consent | Genie's model is never given `place_order`. Code calls it only after a clear yes to the preview just shown |
| A yes that is not quite yes, such as "yes, but make it two" | Only a message that is entirely agreement counts |
| Instructions hidden in restaurant descriptions | Descriptions are never returned by any tool |
| Delivery to an address slipped into the chat | The address comes only from the profile. No tool accepts one |
| Closed restaurants, or food from another city | Refused by the cart, whichever client asks |
| Reading someone else's data | Every query is limited to the signed-in user. Another person's order is "not found" |
| Stolen database | Passwords use Argon2, and tokens are stored only as hashes |

These hold against a hostile client, not only a confused one: `tests/test_mcp_attacks.py` attacks the
MCP server directly.

## Delivery

Orders move by a fixed timetable, from placed to delivered in three minutes. Status is worked out from
the clock, so a restart loses nothing. The rider on the map is simulated and follows a real road.

## Picked for you

New dishes are picked in two steps, in `core/recommendations.py`:

1. **Rules choose what is possible.** Only open restaurants in the user's city, and dishes that fit
   their diet, allergies and budget, are considered.
2. **A taste model puts those in order.** `core/taste.py` turns each dish into a TF-IDF vector of its
   name, cuisine, spice, price and diet. A person's taste is the average of what they ordered, where
   an order counts half as much every 30 days. The closest dishes score highest, helped by rating,
   delivery time, the time of day and the weather. Dishes too much like an earlier pick lose points.

A pick must share a cuisine or a telling word, such as "paneer", with a past dish, so the reason shown
is always true. Someone with no orders gets only the suggestions for the time and weather.

## Trade-offs

| Choice | Why | Cost |
| --- | --- | --- |
| Rules in code, not in the prompt | They hold for every model and client | More code than a longer prompt |
| Genie uses MCP like an outsider | One set of tools to build, test and trust | A few milliseconds per call |
| One backend process | Rate limits, live updates and the order job need no Redis | More servers would need shared storage for these |
| Free models with switching | No cost | Replies are sometimes slow, and wording varies |
| Taste from the user's own orders | Works from the first order, and needs no other people's data | Cannot say "people like you also ordered" |
| Simulated orders | The whole journey fits in a demo | Nothing is really delivered |
| Over the usual budget is a warning | The profile budget is a guide; a limit given for an order is enforced | The user must read the warning |

# Frontend — `public/`

A static, single-page, **state-machine-driven** UI. No framework, no build step — plain
`index.html` + `app.js` + `style.css`, served statically by Express. The defining trait: the page
**reshapes itself** based on the typed SSE events the backend streams back.

## Files
| File | Lines | Role |
|------|-------|------|
| `index.html` | ~161 | Markup skeleton: the `.page-state` blocks, chat dock, and all the (initially hidden) overlays |
| `app.js` | ~494 | All client logic: SSE consumer, renderers, overlays, deeplink handler |
| `style.css` | ~403 | Luxury theme (typography, parallax, card grid, overlays) |
| `assets/` | — | Brand assets: `logo.png`, `wordmark.jpeg`, `ornament.png`, `frame.png`, icons, and AdobeStock ambiance photos used as section backgrounds |

## State machine — `setState(state)` (app.js ~28)
Toggles which `.page-state` block is visible (welcome / results / etc.). `resetToWelcome()`
returns to the landing state. Treat this as the UI's source of truth — render functions assume the
correct state is active.

## The SSE consumer — `sendMessage()` (app.js ~41) ★ central dispatch
POSTs to `/api/chat`, reads the stream line-by-line, parses each `data:` JSON and dispatches on
`parsed.type`:

| Event `type` | Handler | Visible effect |
|--------------|---------|----------------|
| `source` | `showSourceIndicator()` / `updateOrchestrationBadge()` | small badge showing engine + intent (great for demos — shows "Salesforce Apex" live) |
| `text` | append to advisor bubble | streaming typed narrative |
| `products` | `renderProducts()` | product carousel; each card `onclick` → `showDetail(p)` |
| `experiences` | `renderExperiences()` | experience capsules; click → `showExperienceDetail()` |
| `comparison` | `showComparison(p1,p2,narrative)` | side-by-side overlay |
| `customer_care_trigger` | `openCare()` | opens the after-sales pop-in |
| `error` | toast | graceful failure |

A single user turn can emit several of these — the UI renders each independently, which is what
makes it feel "adaptive".

## Overlays
- **Product detail** — `showDetail(p)` / `closeDetail()` (~259). The shape it expects matches both
  the `products` event items and the `/api/product/:code` deeplink payload.
- **Comparison** — `showComparison()` / `closeComparison()` (~234).
- **Customer care pop-in** — `openCare()` / `closeCare()` / `addCareMsg()` / `sendCareMessage()` /
  `showCaseConfirmation()` (~354–399). Implements the **two-step** flow: `sendCareMessageText()`
  POSTs to `/api/customer-care` (qualify via Haiku); when the backend signals the case is ready it
  POSTs to `/api/create-case` and then renders the case number. The two-step split exists to dodge
  Heroku's 30s timeout.
- `Esc` key closes detail/comparison (global `keydown` listener ~276).

## Deeplink handler (app.js ~466) — NEW in v6
On `DOMContentLoaded`, reads `?product=<code>` from the URL. If present:
1. `fetch('/api/product/<code>')`,
2. on success push into `currentProducts` and call `showDetail(p)`,
3. `history.replaceState()` to scrub the query string so a refresh doesn't re-open the overlay.

This is the frontend half of the Agentforce `view_product_detail` action: the agent returns a
`https://maison-beaulieu-v6-…/?product=MB-WD-001` link, and clicking it lands here.

## Misc helpers
`addToBasket()`/`showBasketToast()` (decorative — no real cart), `showToast()`, `getFallback()` /
`getExpFallback()` (placeholder images by category when an item has no image), `addChatMsg()`,
`sleep()`.

## Editing notes
- Read this file before touching `sendMessage()` — adding a backend event type means adding a
  `parsed.type` branch here, or it's silently dropped.
- Renderers assume the active `.page-state`; call `setState()` first.
- No bundler: edit and redeploy directly. Keep everything dependency-free.

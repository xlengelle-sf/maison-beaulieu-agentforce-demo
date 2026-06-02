# Maison Beaulieu — Adaptive Shopping Experience (v6)

> Fictional Parisian luxury fashion house. A custom storefront whose UI **reshapes itself**
> in response to a conversational AI advisor. Built as a Salesforce **Agentforce demo** by
> Xavier Lengellé (Solution Engineering, Salesforce).

![status: demo](https://img.shields.io/badge/status-demo-orange) ![not production](https://img.shields.io/badge/use-not%20production-red) ![license: MIT](https://img.shields.io/badge/license-MIT-blue)

> ⚠️ **Demo, not production.** This is a sales-engineering demonstration, not a production-ready
> application. It favours demo quality and speed over hardening: sessions are in-memory, there are
> no automated tests, error handling is best-effort, and "Maison Beaulieu" is an entirely fictional
> brand. All credentials, org identifiers, Heroku URLs, and personal data have been **removed or
> replaced with placeholders** — see [SETUP.md](SETUP.md) to wire it to your own org. Not affiliated
> with or endorsed by any real company. Provided as-is under the [MIT License](LICENSE).

This repository is a **clean handoff snapshot of v6**, the latest version. It is meant to let
another developer (human or AI agent) pick up the work quickly. Documentation is layered:
this README gives the high-level picture; `docs/` explains each directory and file in detail; and
**[SETUP.md](SETUP.md)** is a step-by-step guide to reproduce the whole demo from scratch (with an
interactive `./setup.sh` helper).

---

## 1. What this demo shows

A shopper talks to an AI advisor in natural language ("a silk dress for a wedding", "compare
those two", "my coat arrived damaged"). Based on intent, the page **adapts**:

- **Product recommendations** → a product carousel appears, curated by Salesforce Apex.
- **Experience recommendations** → "experience capsules" appear (Paris/NY/SF tours, restaurants,
  hotels), curated by a remote **A2A specialist agent** reached through an Agentforce proxy.
- **Product comparison** → a side-by-side overlay with an AI-written comparison narrative.
- **CRM personalization** → if the customer gives their email, their `Preferences__c` record
  boosts matching products and the advisor greets them by name.
- **Customer care** → after-sales complaints open a dedicated support pop-in that qualifies the
  issue and creates a real Salesforce **Case** + confirmation email.
- **Deeplink** → opening the site with `?product=<code>` auto-opens that product's detail overlay
  (used by the Agentforce `view_product_detail` action so the agent can link straight to a product).

## 2. Architecture at a glance

This is the **hybrid architecture** (Apex for data + LLM for reasoning), NOT the native Agent API.
The Agent API returns 404 on SDO orgs, so the Node backend orchestrates everything itself.

```
                          ┌─────────────────────────────────────────────┐
   Browser (public/)      │              Node backend (server.js)         │
   ┌───────────────┐      │                                               │
   │ index.html    │      │  POST /api/chat        ── SSE stream ───►     │
   │ app.js  ◄──────┼──────┤    1. classifyIntent()  → Claude Haiku        │
   │ style.css     │ SSE  │    2. route on intent:                        │
   └───────────────┘      │       • products/refine → Apex Recommender    │
        ▲   │             │       • experiences     → A2A proxy delegate  │
        │   │ fetch        │       • comparison      → Apex Compare        │
        │   ▼             │       • customer_care   → care pop-in trigger │
   adaptive UI            │    3. narrative          → Claude Sonnet       │
                          │                                               │
                          │  GET  /api/product/:code → Apex/SOQL (deeplink)│
                          │  POST /api/customer-care → Claude Haiku (qualify)│
                          │  POST /api/create-case   → Apex CaseCreator    │
                          └───────┬──────────────────────┬────────────────┘
                                  │                      │
                   Client Credentials OAuth        X-API-Key
                                  │                      │
                          ┌───────▼────────┐    ┌────────▼───────────────┐
                          │ Salesforce org │    │ a2a-agentforce-proxy   │
                          │  (alias LVMH)  │    │  (separate Heroku app) │
                          │                │    │   → tourism-curator    │
                          │ Apex actions:  │    │     (specialist agent) │
                          │  Recommender   │    └────────────────────────┘
                          │  ProductCompare│
                          │  ProductDetail │
                          │  CaseCreator   │
                          │ Product2 (+custom fields)
                          │ Preferences__c │
                          └────────────────┘
```

### Two LLM roles
- **Claude Haiku** (`claude-haiku-4-5`) — latency-sensitive: intent classification + customer-care qualification.
- **Claude Sonnet** (`claude-sonnet-4`) — quality-sensitive: recommendation + comparison narrative.

### Why split endpoints
Heroku enforces a hard **30-second HTTP timeout**. Any flow chaining an LLM call + a Salesforce
call is split into two sequential frontend-initiated requests — that is why customer-care
conversation (`/api/customer-care`) and case creation (`/api/create-case`) are separate endpoints.

## 3. Repository layout

| Path | What it is | Detailed doc |
|------|-----------|--------------|
| `server.js` | Node/Express orchestrator — all backend logic | [docs/BACKEND.md](docs/BACKEND.md) |
| `public/` | Static frontend (adaptive single-page UI) | [docs/FRONTEND.md](docs/FRONTEND.md) |
| `catalog.json` | 77-product local catalog (fallback when SF is off) | [docs/DATA.md](docs/DATA.md) |
| `force-app/` | Salesforce metadata (4 Apex classes, custom fields, `Preferences__c`) | [docs/SALESFORCE.md](docs/SALESFORCE.md) |
| `scripts/` | One-off Python + Apex utilities (data seeding, FLS, images) | [docs/SCRIPTS.md](docs/SCRIPTS.md) |
| `context_from_previous_sessions/` | Session journals (v2→v5 history, incl. B2CC) | [docs/SESSIONS.md](docs/SESSIONS.md) |
| `Procfile`, `package.json`, `sfdx-project.json` | Deploy/build config | this README, §6 |

## 4. Version history (short)

| Version | Added |
|---------|-------|
| v1 | Product catalog + Agentforce agent + adaptive frontend |
| v2 | A2A delegation to a tourism specialist (experiences) |
| v3 | Product comparison + `Preferences__c` CRM object + LLM intent classification (replaced regex) |
| v4 | Customer care: Salesforce Case creation + branded email |
| v5 | B2C Commerce Cloud integration experiment (see `session-5`) |
| **v6** | **Product deeplinking** (`?product=<code>` → auto-open detail overlay) — current |

Full per-session detail in [docs/SESSIONS.md](docs/SESSIONS.md).

## 5. Live URLs

- **v6 (this code):** https://YOUR-MAISON-BEAULIEU-APP.herokuapp.com/
- v5 (frozen): https://YOUR-MAISON-BEAULIEU-V5.herokuapp.com/
- A2A proxy dashboard: https://YOUR-A2A-PROXY.herokuapp.com/dashboard

## 6. Run / deploy

### Environment variables (Heroku config vars)
| Var | Purpose |
|-----|---------|
| `SF_INSTANCE_URL` | Salesforce org base URL (LVMH org) |
| `SF_CONSUMER_KEY` / `SF_CONSUMER_SECRET` | Connected App, Client Credentials flow |
| `ANTHROPIC_API_KEY` | Claude API (Haiku + Sonnet) |
| `A2A_PROXY_URL` | A2A proxy base URL (has a default in code) |
| `A2A_PROXY_KEY` | `X-API-Key` for the proxy; **experiences are disabled if unset** |

### Local
```bash
npm install
# create a .env with the vars above
npm start            # → http://localhost:3000
```

### Heroku
```bash
git push heroku main
```
Node pinned to 20.x (`package.json` engines). Process: `web: node server.js` (`Procfile`).

> ⚠️ The backend **degrades gracefully**: with no `SF_CONSUMER_KEY` it falls back to `catalog.json`;
> with no `A2A_PROXY_KEY` experiences are skipped; if the Anthropic call fails, intent defaults to `products`.

## 7. Salesforce target org

- Alias **`LVMH`** in `sf` CLI · Org `00DXXXXXXXXXXXXXXX` · SDO, expires 2026-11-27
- Auth from the backend uses **Client Credentials flow** (Consumer Key/Secret), not the CLI session.
- Agent: `Maison_Beaulieu_Shopper` (`0XxXXXXXXXXXXXXXXX`), AiAuthoringBundle / AgentScript.
- See [docs/SALESFORCE.md](docs/SALESFORCE.md) for the Apex actions, custom fields, and known gotchas.

## 8. Pointers for whoever picks this up

- The **single most important pattern** is LLM intent classification in `classifyIntent()`
  (`server.js`). Everything routes off its JSON output. Start there.
- The frontend is **state-machine driven** (`setState()` toggles `.page-state` blocks). Read
  `docs/FRONTEND.md` before touching the SSE consumer in `app.js`.
- Product names in this org are stored **without accents** ("Robe Soiree Etoilee"). All matching
  is accent-insensitive on purpose. Do not "fix" the data.
- Open items / next steps are tracked in [docs/SESSIONS.md](docs/SESSIONS.md) §"Open items".

# Session 2 — A2A Experience Delegation + Mixed Product/Experience Frontend

**Date:** April 8-9, 2026  
**Starting point:** Maison Beaulieu v2-dev (products-only, Claude + SF Apex)  
**End point:** Maison Beaulieu v3-dev (products + experiences via A2A protocol)

---

## 1. Context & Starting State

### What existed before this session
- **v1-stable** (`maison-beaulieu-shop` on Heroku) — original frozen demo
- **v2-dev** (`maison-beaulieu-v2` on Heroku) — working adaptive shopping site with:
  - Node.js Express backend on Heroku
  - Claude Sonnet for narrative generation
  - Salesforce Apex `MaisonBeaulieuRecommender` for product scoring
  - SSE streaming to frontend (text + products)
  - 77-product luxury catalog in Salesforce Product2
  - Parallax hero, product carousel, detail overlay
- **A2A Agentforce Proxy** already deployed at `a2a-agentforce-proxy` on Heroku with NFL + Econ agents registered
- **Salesforce SDO org** (alias `LVMH`, org ID `00DXXXXXXXXXXXXXXX`)

### Repos examined
- `github.com/xlengelle-sf/a2a-agentforce-installer` — one-click proxy installer
- `github.com/xlengelle-sf/a2a-agentforce-proxy` — the proxy source (TypeScript)

---

## 2. Architecture Decided

### Core principle
Agentforce is the orchestrator. The Node.js backend acts as a transparent proxy for Agentforce's decision-making. When the user's query opens a door to experiential content, the system delegates to a specialist A2A tourism agent via the existing proxy.

### Flow
```
User Query
    ↓
Node.js Backend (intent detection: products / experiences / both)
    ├── Products → Salesforce Apex MaisonBeaulieuRecommender
    ├── Experiences → A2A Proxy delegate → Tourism A2A Agent (Claude-powered)
    └── Both → parallel calls to SF Apex + A2A Proxy
    ↓
Claude Sonnet (narrative weaving products + experiences together)
    ↓
SSE stream to frontend:
  - type=source (orchestration metadata)
  - type=text (streaming narrative)
  - type=products (carousel cards from SF)
  - type=experiences (carousel cards from A2A agent)
    ↓
Frontend renders all cards homogeneously in same carousel
```

### Key design decision: homogeneous card format
Experience capsules use the same JSON shape as product cards:
- `name`, `image`, `price`, `category`, `description`
- Extra fields: `type: "experience"`, `subcategory`, `city`, `cta_text`, `cta_url`, `highlight`
- Frontend renders them identically with a gold badge showing subcategory

---

## 3. Phase 1 — Tourism A2A Agent Creation

### What was built
A standalone Node.js A2A-compatible agent deployed on Heroku.

- **App name:** `mb-tourism-a2a-agent`
- **URL:** `https://YOUR-TOURISM-AGENT.herokuapp.com/`
- **Agent Card:** `/.well-known/agent-card.json`
- **A2A Endpoint:** `POST /a2a` (JSON-RPC 2.0, `tasks/send`)
- **Auth:** Bearer token (`API_KEY` env var)
- **LLM:** Claude Sonnet 4 via Anthropic API
- **Local path:** `/Users/xlengelle/Code/shopper-agent/tourism-a2a-agent/`

### Agent capabilities
- Expert in Paris, New York, San Francisco luxury experiences
- Returns structured JSON with `introduction` + `capsules[]` array
- Each capsule has: name, category, subcategory, city, description, price, image, cta_text, cta_url, highlight, type
- Curated experience database with ~18 verified entries (real URLs + real Unsplash images)

### Curated experience database (verified URLs)
The agent's system prompt includes a hardcoded database of experiences with verified:
- **Booking URLs:** GetYourGuide, bateaux-mouches.fr, le-train-bleu.com, tourdargent.com, pavillon-de-la-reine.com, booking.com, peterluger.com, pdtnyc.com, alcatrazcruises.com, statebirdsf.com
- **Image URLs:** All Unsplash photos verified returning HTTP 200
- Categories: tours, cruises, restaurants, hotels per city

### Technical notes
- `dotenv` made optional (`try/catch`) for Heroku compatibility
- In-memory conversation store with 30min TTL
- JSON parsing with markdown fence stripping fallback
- Timing-safe auth comparison via `crypto.timingSafeEqual`

---

## 4. Phase 2 — Proxy Registration

### What was done
- Cloned the proxy repo locally to `/Users/xlengelle/Code/shopper-agent/a2a-proxy-fork/`
- Added `tourism-curator` to `config/external-agents.json`:
  ```json
  {
    "alias": "tourism-curator",
    "url": "https://YOUR-TOURISM-AGENT.herokuapp.com",
    "description": "Luxury tourism curation agent...",
    "authType": "bearer",
    "authToken": "ENV:TOURISM_AGENT_TOKEN"
  }
  ```
- Set `TOURISM_AGENT_TOKEN` config var on the proxy Heroku app
- Pushed to Heroku — proxy redeployed with 3 agents (NFL, Econ, Tourism)

### Verified
- `POST /api/v1/delegate` with `agentAlias: "tourism-curator"` returns structured capsules
- Full chain: Proxy → A2A JSON-RPC → Tourism Agent → Claude → JSON response → Proxy → caller

---

## 5. Phase 3 — Backend Routing (server.js)

### Changes to `app-v2-dev/server.js`

#### New config vars
```javascript
const A2A_PROXY_URL = process.env.A2A_PROXY_URL;
const A2A_PROXY_KEY = process.env.A2A_PROXY_KEY;
```

#### New function: `callExperienceCurator(message)`
- Calls `POST {A2A_PROXY_URL}/api/v1/delegate` with `X-API-Key` header
- Body: `{ agentAlias: "tourism-curator", message }`
- Parses JSON response, ensures each capsule has `type: "experience"`

#### New function: `detectIntent(message)`
- Keyword scoring: experience keywords vs product keywords
- Returns `"products"` | `"experiences"` | `"both"`
- Thresholds: `both` if ≥1 exp AND ≥1 prod keyword; `experiences` if ≥2 exp keywords
- Experience keywords: experience, visite, tour, restaurant, hotel, romantic, paris, nyc, sf, cruise, jazz, cabaret, etc.
- Product keywords: dress, bag, perfume, shoe, jewelry, watch, fashion, style, buy, gift, etc.

#### Modified `/api/chat` endpoint
- Step 0: `detectIntent(message)` → determines routing
- Step 1: If `products` or `both` → `callSfRecommender()`
- Step 2: If `experiences` or `both` → `callExperienceCurator()`
- Step 3: Claude narrative with both product + experience context
- SSE events: `source`, `text`, `products`, `experiences`

#### Modified `handleClaudeWithSfData()`
- New 5th parameter: `experiences`
- System prompt now includes experience introduction when available
- Claude instructed to weave experiences naturally into narrative
- Language forced to ENGLISH always

---

## 6. Phase 4 — Frontend Changes

### `public/app.js`

#### SSE handling
- New handler for `type === 'experiences'` → calls `renderExperiences()`

#### `renderExperiences(capsules, introduction)`
- Appends experience cards to the same `#product-grid` as products
- Cards have class `experience-card` + gold badge (`.exp-badge`) showing subcategory
- Image fallback via `getExpFallback(subcategory, city)`
- Click opens `showExperienceDetail(c)` (not `showDetail`)

#### `showExperienceDetail(c)`
- Hides "Add to Bag" + "Wishlist" buttons
- Shows gold "Réserver" CTA button linking to real booking URL (opens in new tab)
- `showDetail(p)` (for products) restores product buttons and hides CTA

#### `getExpFallback(sub, city)`
- Fallback images by subcategory: tour, restaurant, hotel, cultural, adventure, wellness
- Fallback images by city: Paris, New York, San Francisco
- All Unsplash URLs verified

#### Unified orchestration badge (`updateOrchestrationBadge()`)
Replaces the old separate product/experience badges. Shows under the carousel:
- Line 1: "Orchestration done by **Agentforce**"
- Line 2 (conditional): "Products curated by **Salesforce Agentforce** · Apex Recommender · X results"
- Line 3 (conditional): "Experiences curated by **A2A Tourism Agent** via Agentforce Proxy · X capsules"

#### Source indicator
- "Local" pill removed — only Salesforce pill shown when products come from Apex

### `public/style.css`
- `.exp-badge` — gold pill overlay on experience cards (absolute positioned, top-left)
- `.detail-cta-btn` — gold booking button for experience detail view
- `.orch-title` / `.orch-line` — orchestration badge typography
- `.a2a-dot` — gold dot indicator for A2A source

---

## 7. Bug Fixes Applied During Session

| # | Issue | Fix |
|---|-------|-----|
| 1 | `dotenv` module not found on Heroku | Made optional with `try/catch` |
| 2 | "show" keyword triggered false positive experience intent | Removed "show" from experience keywords |
| 3 | Intent threshold too strict (needed ≥2 on both sides) | Changed to ≥1 each for "both", ≥2 exp for "experiences" |
| 4 | Broken Unsplash URLs (Claude inventing IDs) | Added curated database of 18 verified experiences in agent prompt |
| 5 | Experience detail showing "Add to Bag" instead of "Réserver" | Hide product buttons, show CTA link for experiences |
| 6 | Booking URLs not real | Curated database with real GetYourGuide, venue, Booking.com URLs |
| 7 | Mixed French/English responses | Forced ENGLISH in both tourism agent and Claude narrative prompts |
| 8 | "Local" pill showing in top-right | Removed — only SF pill appears |
| 9 | Separate product/experience badges | Unified "Orchestration done by Agentforce" badge |
| 10 | MET Gala query "find me the best experiences" not triggering | Relaxed threshold: 1 exp + 1 prod keyword → "both" |

---

## 8. Version Forking & Repository Management

### End-of-session state

| Version | Directory | Heroku App | URL | Status |
|---------|-----------|------------|-----|--------|
| v1-stable | `app-v1-stable/` | `maison-beaulieu-shop` | ...shop-XXXX... | Frozen |
| v2-stable | `app-v2-stable/` | `maison-beaulieu-v2` | ...v2-XXXX... | Frozen (A2A working) |
| **v3-dev** | **`app-v3-dev/`** | **`maison-beaulieu-v3`** | **...v3-XXXX...** | **Active workspace** |

### GitHub
- **Repo:** `github.com/xlengelle-sf/maison-beaulieu-app` (private)
- Contains v2-stable snapshot on `main` branch
- v3-dev has `origin` remote pointing to this repo

### Forking procedure
1. `app-v2-dev/` copied to `app-v2-stable/` (snapshot)
2. v2-stable code pushed to new private GitHub repo
3. v2-stable copied to `app-v3-dev/` with fresh git init
4. New Heroku app `maison-beaulieu-v3` created (EU region)
5. All config vars copied from v2 to v3
6. Code deployed and smoke-tested

---

## 9. Infrastructure Reference

### 5 Heroku Apps
| App | Role | Region |
|-----|------|--------|
| `maison-beaulieu-shop` | v1 frozen demo | EU |
| `maison-beaulieu-v2` | v2 frozen (A2A) | EU |
| `maison-beaulieu-v3` | v3 active dev | EU |
| `a2a-agentforce-proxy` | A2A ↔ Agentforce proxy | US |
| `mb-tourism-a2a-agent` | Tourism curation A2A agent | EU |

### Config vars on v3 (maison-beaulieu-v3)
- `AGENT_MODE=claude`
- `ANTHROPIC_API_KEY=<REDACTED — see your password manager>`
- `SF_INSTANCE_URL=https://YOUR_ORG.my.salesforce.com`
- `SF_CONSUMER_KEY=<REDACTED>`
- `SF_CONSUMER_SECRET=<REDACTED>`
- `A2A_PROXY_URL=https://YOUR-A2A-PROXY.herokuapp.com`
- `A2A_PROXY_KEY=<REDACTED>`

### Proxy Dashboard Access
- **URL:** `https://YOUR-A2A-PROXY.herokuapp.com/dashboard`
- **User:** `<REDACTED>`
- **Pass:** `<REDACTED>`
- Shows real-time outbound conversations (Agentforce → tourism-curator)

### Salesforce Org (LVMH)
- **Org ID:** `00DXXXXXXXXXXXXXXX`
- **Username:** `your-org-user@example.com`
- **Password:** `<REDACTED>`
- **Instance:** `https://YOUR_ORG.my.salesforce.com`
- **Agent:** `Maison Beaulieu Personal Shopper` (API: `Maison_Beaulieu_Shopper`)
- **Apex Actions:** MaisonBeaulieuRecommender, MaisonBeaulieuCatalogOverview, MaisonBeaulieuProductSearch

---

## 10. Test Results (end of session)

| Scenario | Intent | SF Products | A2A Experiences |
|----------|--------|-------------|-----------------|
| "silk dresses for wedding" | `products` | 5 (Apex) | 0 |
| "soirée romantique Paris" | `experiences` | 0 | 3 capsules |
| "dress for romantic dinner + experiences" | `both` | 5 (Apex) | 3 capsules |
| "MET Gala dress + experiences around it" | `both` | 5 (Apex) | 3 capsules (NYC) |

All experience images verified HTTP 200. All booking URLs verified accessible.

---

## 11. Potential Next Steps
- Attempt Agentforce Agent API activation on SDO org for native orchestration
- Add more cities / experience types to the curated database
- Improve visual transitions (animation when experience cards appear)
- Add "Powered by A2A Protocol" visual indicator for demo storytelling
- Test with Agentforce External Services for native SF → proxy → agent delegation
- Multi-turn conversation support for experience follow-ups

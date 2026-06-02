# SETUP — Reproducing Maison Beaulieu v6 from scratch

This guide takes you from an empty machine + a fresh Salesforce org to a fully working
Maison Beaulieu demo. It is written to be followed by **a human** *or* **another AI coding agent**
(e.g. Claude Code). There's an interactive helper, `setup.sh`, that automates most of it — but this
document explains every step, the order, and *why*, so you can also do it by hand or debug when the
script stops.

> **TL;DR**
> ```bash
> cp .env.example .env      # then fill it in (see §3)
> ./setup.sh                # interactive menu — choose "A" to run all steps in order
> ```

---

## 0. Mental model (read this first)

Maison Beaulieu is a **hybrid Agentforce demo**: a Node/Express app on Heroku is the orchestrator,
Salesforce Apex provides the data, and Claude provides the reasoning. The native Agent API is **not**
used (it 404s on SDO orgs). So "setting up the demo" means wiring **four** things together:

```
  ┌─ 1. This Node app (frontend + orchestrator)  → Heroku
  ├─ 2. A Salesforce org (alias LVMH)            → Apex actions + Product2 data + Preferences__c
  ├─ 3. Claude API                               → ANTHROPIC_API_KEY
  └─ 4. (optional) A2A proxy + tourism agent     → separate Heroku app, enables "experiences"
```

Only #1–#3 are required. #4 (experiences) is optional — without it, product recommendations,
comparison, CRM personalization, customer care, and deeplinks all still work.

**Architecture, file-by-file:** see `README.md` (high level) and `docs/` (per-directory deep dives).
Start with `docs/BACKEND.md` → `classifyIntent()` is the heart of the system.

---

## 1. Prerequisites

| Tool | Why | Install |
|------|-----|---------|
| **Git** | clone/version | `xcode-select --install` or `brew install git` |
| **Node.js ≥ 20** | runs the app (pinned 20.x) | `brew install node` or `nvm install 20` |
| **npm** | deps | ships with Node |
| **Python 3** | seed/maintenance scripts (stdlib only) | `brew install python` |
| **Salesforce CLI (`sf`)** | deploy Apex, run anonymous apex | `npm install -g @salesforce/cli` |
| **Heroku CLI** | create/deploy/config apps | `brew tap heroku/brew && brew install heroku` |
| **jq** | JSON in shell (Heroku config) | `brew install jq` |
| **curl** | health checks, proxy installer | ships with macOS |

You also need accounts: a **Heroku** account (billing enabled — Redis add-on for the proxy needs
it), an **Anthropic API key**, and a **Salesforce org with API access** (SDO is fine for the hybrid
path; you do *not* need Agentforce entitlements for this demo).

> On the reference Mac, `sf` and `heroku` live in `/opt/homebrew/bin`. `setup.sh` prepends that to
> `PATH` automatically. If yours differ, adjust or ensure they're on `PATH`.

`setup.sh` → menu option **1** verifies all of this and can Homebrew-install what's missing.

---

## 2. Logins

```bash
heroku login                     # browser-based; setup.sh menu 2 checks this
sf org login web --alias LVMH --instance-url https://login.salesforce.com   # menu 3
```

The `sf` CLI session is used for **deploys and anonymous apex**. The running app authenticates
**separately**, via Connected App Client Credentials in `.env` (next section). They are independent
on purpose — the app never relies on your CLI session.

> Port-1717 conflicts during `sf org login web` are common. Close any other in-flight `sf` logins
> and retry, or use `sf org login device`.

---

## 3. The Connected App + `.env`

The app and the Python scripts authenticate to Salesforce with the **OAuth 2.0 Client Credentials
flow**. In the target org you need an **External/Connected App** with:

- Client Credentials flow **enabled**, run-as an API-enabled user.
- OAuth scopes: `api`, `refresh_token`/`offline_access` (and `sfap_api`, `chatbot_api` if you also
  wire the native agent — not needed for the hybrid app).
- Note its **Consumer Key** and **Consumer Secret**.

Then create `.env` (git-ignored) from the template:

```bash
cp .env.example .env
```

| Var | Required | What |
|-----|:--:|------|
| `SF_INSTANCE_URL` | ✅ | Org base URL, e.g. `https://xxxx.my.salesforce.com` |
| `SF_CONSUMER_KEY` | ✅ | Connected App Consumer Key |
| `SF_CONSUMER_SECRET` | ✅ | Connected App Consumer Secret |
| `ANTHROPIC_API_KEY` | ✅ | Claude API key (Haiku + Sonnet) |
| `A2A_PROXY_URL` | ⬜ | Proxy base URL (set after §6) |
| `A2A_PROXY_KEY` | ⬜ | Proxy delegate key — **experiences disabled if blank** |

`setup.sh` menu **4** writes `.env` interactively (handles secrets with special characters safely).

> **Security:** `.env` is in `.gitignore`. The repo ships **no real secrets** — the Python scripts
> read everything from the environment, and the session journals in
> `context_from_previous_sessions/` have had their credentials redacted. Keep it that way.

---

## 4. Deploy Salesforce metadata  ⚠️ order matters

```bash
sf project deploy start --source-dir force-app --target-org LVMH      # classes + fields + object
sf apex run --file scripts/grant_fls.apex --target-org LVMH           # ← DO THIS IMMEDIATELY AFTER
```

**Why the FLS step is not optional:** deploying a custom field can succeed while the API still reads
`null`, because Field-Level Security isn't auto-granted to the integration user. `grant_fls.apex`
creates a permission set with `FieldPermissions` on all 6 Product2 custom fields and assigns it.
Skip it and you'll waste an hour wondering why `Style_Keywords__c` is always empty.

What gets deployed (detail in `docs/SALESFORCE.md`):
- 4 Apex `@InvocableMethod` classes: `MaisonBeaulieuRecommender`, `MaisonBeaulieuProductCompare`,
  `MaisonBeaulieuProductDetail`, `MaisonBeaulieuCaseCreator`.
- 6 custom fields on `Product2` + the `Preferences__c` object with 7 fields.

`setup.sh` menu **5** does both (deploy + FLS).

---

## 5. Seed products & test data

The Python scripts read `SF_*` from the environment. Source `.env` first, then run them
(or just use `setup.sh` menu **6**, which sources `.env` for you):

```bash
set -a; source .env; set +a

python3 scripts/create_50_products.py     # create the casual-chic product set
python3 scripts/enrich_products.py        # style keywords / fit / sizes
python3 scripts/fix_all_images.py         # repair image URLs

sf apex run --file scripts/create_contact.apex      --target-org LVMH   # test Contact "Caroline"
sf apex run --file scripts/update_caroline_prefs.apex --target-org LVMH # her CRM style prefs
```

`catalog.json` (77 products) is the local fallback and the seed reference. Field mapping
(`code`↔`ProductCode`, `price`↔`Item_MSRP__c`, …) is documented in `docs/DATA.md`.
Note: product **names are stored without accents** on purpose — don't "fix" them, the matching code
is accent-insensitive (`docs/SALESFORCE.md`).

---

## 6. (Optional) A2A proxy — enables "experiences"

Experiences (Paris/NY/SF tours, restaurants, hotels) are served by a **separate** Heroku app: an
A2A proxy that delegates to a tourism specialist agent. There's an **official one-click installer**
— don't rebuild it:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xlengelle-sf/a2a-agentforce-installer/main/install.sh)
```

It installs deps, provisions Redis, generates secrets, and deploys the proxy
(`github.com/xlengelle-sf/a2a-agentforce-proxy`). It asks for only 3 things: Heroku app name,
dashboard user, dashboard password. **Salesforce config is done afterwards** in the proxy's web
**Setup Wizard** (org URL, Connected App, Agent ID).

After it finishes:
1. Copy the proxy URL → `A2A_PROXY_URL` in `.env`.
2. Copy the generated delegate key → `A2A_PROXY_KEY` in `.env`.
3. In the proxy dashboard, register the **`tourism-curator`** specialist agent so delegation
   resolves (the app calls `${A2A_PROXY_URL}/api/v1/delegate`; see `docs/BACKEND.md`).

`setup.sh` menu **7** runs the installer and reminds you of these post-steps.

---

## 7. Run / deploy the app

### Local
```bash
npm install
npm start                      # → http://localhost:3000
```

### Deploy to a new Heroku app
```bash
heroku create my-maison-beaulieu --region eu
# push every .env var to Heroku — use JSON-safe loop, NEVER `heroku config -s` (it mangles quotes):
while IFS='=' read -r k v; do [ -n "$k" ] && [ -n "$v" ] && heroku config:set -a my-maison-beaulieu "$k=$v"; done < .env
heroku git:remote -a my-maison-beaulieu
git push heroku HEAD:main
```
`setup.sh` menu **8** does install / local run / Heroku deploy (with the safe config-var push).

> **Heroku 30s timeout:** any flow chaining an LLM call + a Salesforce call is split into two
> requests (customer care: `/api/customer-care` then `/api/create-case`). Keep that pattern if you
> add features. See `docs/BACKEND.md`.

---

## 8. Verify it works (smoke tests)

With the app running (local or Heroku), `BASE` = its URL:

```bash
BASE=http://localhost:3000     # or your Heroku URL

# Catalog loads
curl -s "$BASE/api/catalog" | jq 'length'                 # → 77

# Deeplink endpoint (v6) — exact ProductCode
curl -s "$BASE/api/product/MB-WD-001" | jq '{name, price}' # → product JSON
curl -s -o /dev/null -w "%{http_code}\n" "$BASE/api/product/INVALID"  # → 404

# Chat (SSE) — product intent should route to Salesforce Apex
curl -sN -X POST "$BASE/api/chat" -H 'Content-Type: application/json' \
  -d '{"message":"a silk dress for a wedding","sessionId":"smoke-1"}' | head -20
```

In a browser, also check:
- `"$BASE/?product=MB-WD-001"` → product detail overlay auto-opens, then the URL cleans to `/`.
- Type *"compare the first two"* after a recommendation → comparison overlay.
- Type *"my coat arrived damaged"* → customer-care pop-in → creates a real Case.

---

## 9. Recommended order (the whole thing, condensed)

```
1. Prereqs            (setup.sh ▸ 1)
2. Logins             (setup.sh ▸ 2,3)   heroku login · sf org login web --alias LVMH
3. .env               (setup.sh ▸ 4)     Connected App key/secret + ANTHROPIC_API_KEY
4. SF metadata        (setup.sh ▸ 5)     deploy force-app  →  grant_fls.apex  (in that order!)
5. Seed data          (setup.sh ▸ 6)     products → enrich → images → contact → prefs
6. A2A proxy          (setup.sh ▸ 7)     optional; then put proxy URL+key in .env
7. Run / deploy       (setup.sh ▸ 8)     npm start  or  git push heroku
8. Verify             (§8 above)
```
Or just run `./setup.sh` and pick **A** (all, in order). Every step is idempotent and asks first.

---

## 10. Notes for an AI coding agent (Claude Code etc.)

If you're an agent picking this up:

- **Read `README.md` then `docs/BACKEND.md` before editing.** Routing is entirely driven by
  `classifyIntent()` in `server.js`; adding a behaviour usually means a new intent there **and** a
  matching `parsed.type` branch in `public/app.js` (`docs/FRONTEND.md`).
- **Never commit secrets.** `.env` is git-ignored; scripts read env vars; journals are redacted.
  Keep the repo clean if you regenerate docs or scripts.
- **Salesforce specifics that will bite you** (all in `docs/SALESFORCE.md`): FLS must be granted
  after field deploy; Apex referenced by an active agent can't be PATCHed (use `sf project deploy`
  or the MetadataContainer pattern); product names are accent-free by design.
- **Heroku specifics**: `heroku` may need its full path (`/opt/homebrew/bin/heroku`); never use
  `heroku config -s` (mangles quotes) — use `heroku config --json | jq` or per-key `config:set`;
  large file writes from tooling should be chunked.
- **The deeplink base URL is hardcoded** in `MaisonBeaulieuProductDetail.cls` (`FRONTEND_BASE`). If
  you fork to a new Heroku app, update that constant or the agent will link to the old dyno.
- **Forking convention**: freeze the current version, copy to `app-vN-dev/`, new Heroku app, copy
  config vars (JSON-safe), deploy. History in `docs/SESSIONS.md`.
- Outstanding items are listed in `docs/SESSIONS.md` → "Open items".

---

## 11. Troubleshooting

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| Custom fields read `null` from API | FLS not granted | run `scripts/grant_fls.apex` |
| `/api/product/:code` always 404 | wrong `ProductCode`, or data not seeded | seed (§5); codes are `MB-XX-###` |
| Experiences never appear | `A2A_PROXY_KEY` blank or agent not registered | set key in `.env`; register `tourism-curator` in proxy wizard |
| Agent link shows `URL_Redacted` | Winter '26 Trusted-URL enforcement | add the frontend origin in Setup → Security → **Trusted URLs** (not CSP Trusted Sites) |
| `sf org login web` hangs | port 1717 busy | close other logins, or `sf org login device` |
| Heroku deploy: config vars look corrupted | used `heroku config -s` | re-set with `heroku config --json`/`config:set` |
| App falls back to local catalog | `SF_CONSUMER_KEY/SECRET` missing/invalid | check `.env`; token call in `getSfToken()` |
| Intent always classified `products` | Anthropic call failing (the fallback) | check `ANTHROPIC_API_KEY` and logs |

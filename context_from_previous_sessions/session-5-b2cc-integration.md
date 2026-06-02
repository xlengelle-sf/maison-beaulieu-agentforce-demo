# Session 5 — B2C Commerce Integration

**Date:** April 21, 2026
**Branch:** v5-dev (forked from v4-stable)
**Heroku:** maison-beaulieu-v5 (https://YOUR-MAISON-BEAULIEU-V5.herokuapp.com/)

---

## B2C Commerce Cloud Instance

- **Sandbox:** YOUR-SANDBOX
- **Hostname:** YOUR-SANDBOX.dx.commercecloud.salesforce.com
- **Short Code:** YOUR-SHORTCODE
- **Tenant ID:** YOUR-SANDBOX
- **Organization ID:** f_ecom_YOUR-SANDBOX
- **Site ID:** maisonbeaulieu
- **Master Catalog:** apparel-m-catalog

### SLAS Credentials (Shopper APIs — READ)
- **Client ID:** <CLIENT_ID_REDACTED>
- **Client Secret:** <REDACTED>

### Account Manager Credentials (Admin APIs — WRITE)
- **Client ID:** <CLIENT_ID_REDACTED>
- **Client Secret:** <REDACTED>
- **Token Endpoint Auth Method:** client_secret_post
- **Token URL:** https://account.demandware.com/dwsso/oauth2/access_token
- **Scopes (Allowed):** sfcc.products.rw, sfcc.catalogs.rw, sfcc.orders.rw, sfcc.customers.rw, sfcc.customobjects.rw, sfcc.promotions.rw, sfcc.inventory.rw, sfcc.price-books.rw

### WebDAV / Business Manager Access
- **Hostname:** YOUR-SANDBOX.dx.commercecloud.salesforce.com
- **WebDAV Access Key:** <REDACTED>
- **Usage:** Upload XML imports, trigger jobs, deploy cartridges, configure OCAPI

---

## Migration Status (April 21, 2026)

| Element | Status | Method |
|---------|--------|--------|
| 77 products created | ✅ | SCAPI Admin Products PUT |
| Names + descriptions (markup) | ✅ | PUT with {"default": {"source": "..."}} |
| Online flag + searchable | ✅ | All set to true |
| Master catalog assignment | ✅ | owning_catalog_id: apparel-m-catalog |
| Categories (8) | ❌ → XML ready | catalog-storefront.xml generated |
| Price Book (EUR) | ❌ → XML ready | pricebook-mb.xml generated |
| Product images | ❌ → XML ready | product-images.xml generated |
| Search index rebuild | ❌ | Needs BM/WebDAV access |

## SCAPI Admin API Availability (on this instance)

| API | Status | Notes |
|-----|--------|-------|
| Products | ✅ Works | CRUD via PUT/GET/DELETE/PATCH |
| Catalogs | ❌ 404 | Not deployed on this instance |
| Price Books | ❌ 404 | Not deployed |
| Customers | ❌ 404 | Not deployed |
| Orders | ❌ 404 | Not deployed |
| Custom Objects | ❌ 404 | Not deployed |
| OCAPI | ❌ 403 | Client not whitelisted in BM |

## Key B2CC API Patterns Learned

1. **Products PUT requires `owning_catalog_id`** — mandatory field
2. **Markup fields:** `shortDescription`/`longDescription` use `{"default": {"source": "text"}}` NOT `{"default": "text"}`
3. **Account Manager auth:** Use `client_secret_post` (credentials in POST body), NOT Basic Auth header
4. **Images:** `imageGroups` accepts external URLs but does NOT persist them — use XML import instead
5. **Custom attributes (`c_*`):** Silently ignored if not defined in BM System Object Types
6. **DNS cache overflow (503):** Transient proxy issue — retry resolves; real errors show as 401/400/404

## Skills Created

3 Claude skills installed in project:
1. **b2cc-management** — B2C DX MCP Server tools (deploy, schemas, bundles)
2. **b2cc-api** — SCAPI architecture (Shopper/Admin APIs, SLAS, Custom APIs, hooks)
3. **agentforce-api** — Agentforce platform (Agent API, Models API, Script, DX, Actions)

## Next Steps

1. Use WebDAV access key to import XML files (categories, prices, images)
2. Configure OCAPI to whitelist AM client
3. Rebuild search index
4. Integrate B2CC Shopper Search into the backend
5. Add basket management + checkout flow


## WebDAV Credentials (confirmed working)
- **BM Username:** <REDACTED>
- **WebDAV Access Key:** <REDACTED>
- **WebDAV Base URL:** https://YOUR-SANDBOX.dx.commercecloud.salesforce.com/on/demandware.servlet/webdav/Sites/Impex/src/instance/

## Files Uploaded to WebDAV ✅
1. catalog-storefront.xml — 8 categories + 77 assignments (HTTP 201)
2. pricebook-mb.xml — Price book EUR + 77 price entries (HTTP 201)
3. product-images.xml — Images + custom attrs for 77 products (HTTP 201)

## Import Trigger (manual — OCAPI not configured for these clients)
In BM (https://YOUR-SANDBOX.dx.commercecloud.salesforce.com):
1. Administration > Site Development > Import & Export
2. Upload > Select from Impex/src/instance/
3. Import catalog-storefront.xml → catalog: storefront-catalog-m (merge mode)
4. Import pricebook-mb.xml → as Price Book
5. Import product-images.xml → catalog: apparel-m-catalog (merge mode)
6. Verify storefront-catalog-m is assigned to site maisonbeaulieu
7. Rebuild search index: Administration > Sites > maisonbeaulieu > Search Indexes

To enable programmatic import, ask Faustine to:
→ BM > Administration > Site Development > Open Commerce API Settings > Data API
→ Add client_id <CLIENT_ID_REDACTED> with read/write permissions

## ACCESS AUDIT (April 21, 2026)

### What WORKS today

| Capability | Method | Status |
|-----------|--------|--------|
| Products CRUD (create/read/update/delete) | SCAPI Admin (AM token) | ✅ |
| Shopper Product Search | SLAS Shopper API | ✅ (0 hits — needs index) |
| Shopper Categories | SLAS Shopper API | ✅ |
| Shopper Stores | SLAS Shopper API | ✅ |
| WebDAV upload (Impex, Cartridges) | BM user + access key | ✅ |

### What DOESN'T work

| Capability | Method | Issue | Fix needed |
|-----------|--------|-------|------------|
| Catalogs, Categories (write) | SCAPI Admin | 404 — API not deployed on instance | Cannot fix — SCAPI rollout by SF |
| Price Books (write) | SCAPI Admin | 404 | Same |
| Customers (read/write) | SCAPI Admin | 404 | Same |
| Orders (read/write) | SCAPI Admin | 404 | Same |
| Custom Objects (read/write) | SCAPI Admin | 404 | Same |
| Promotions, Coupons | SCAPI Admin | 404 | Same |
| Inventory | SCAPI Admin | 404 | Same |
| Customer Groups | SCAPI Admin | 404 | Same |
| Jobs (trigger imports, reindex) | SCAPI Admin | 404 | Same |
| OCAPI Data API (ALL endpoints) | OCAPI + AM token | **403 — client not whitelisted** | **Faustine: OCAPI settings in BM** |
| OCAPI BM User Grant | OCAPI + BM creds | **400 — client not configured** | **Faustine: add client to OCAPI** |
| TSOB (customer lookup) | SLAS trusted system | **400 — IDP hint missing** | **Faustine: configure IDP on SLAS client** |
| Get Product by ID (Shopper) | SLAS Shopper API | 404 — product not on site | Import catalog-storefront.xml + reindex |
| Shopper Experience (pages) | SLAS Shopper API | 404 — no pages configured | Normal for new site |

### Root cause

Most SCAPI Admin APIs (Catalogs, Customers, Orders, etc.) are simply **not deployed** on this SDO sandbox — only Products is live. The alternative is **OCAPI Data API**, which CAN do everything, but the AM client needs to be **whitelisted in Business Manager**.

## ONE-TIME REQUEST FOR FAUSTINE

### Message to copy-paste:

---

**Faustine, voici la liste unique de ce qu'il faudrait configurer dans Business Manager
pour que je sois autonome sur l'instance B2CC YOUR-SANDBOX (sandbox YOUR-SANDBOX).**

**1. OCAPI Data API — whitelister les 2 clients** (le plus important)

Dans BM → Administration → Site Development → Open Commerce API Settings → onglet "Data API"

Ajouter cette config JSON (Global, pas par site) :

```json
{
  "clients": [
    {
      "client_id": "<CLIENT_ID_REDACTED>",
      "resources": [
        { "resource_id": "/**", "methods": ["get","post","put","patch","delete"], "read_attributes": "(**)", "write_attributes": "(**)" }
      ]
    },
    {
      "client_id": "<CLIENT_ID_REDACTED>",
      "resources": [
        { "resource_id": "/**", "methods": ["get","post","put","patch","delete"], "read_attributes": "(**)", "write_attributes": "(**)" }
      ]
    }
  ]
}
```

→ Ça me débloque : catalogs, categories, customers, orders, custom objects, promotions, inventory, price books, jobs (import, search index rebuild).

**2. Déclencher les 3 imports déjà uploadés sur WebDAV**

Les fichiers sont dans Impex/src/instance/ :
- `catalog-storefront.xml` → importer dans catalog "storefront-catalog-m" (mode merge)
- `pricebook-mb.xml` → importer comme Price Book
- `product-images.xml` → importer dans catalog "apparel-m-catalog" (mode merge)

BM → Administration → Site Development → Import & Export → Upload (ils sont déjà dans instance/)

**3. Assigner le storefront catalog au site**

BM → Merchant Tools → Products & Catalogs → Catalogs → storefront-catalog-m → cocher le site "maisonbeaulieu"

**4. Rebuild search index**

BM → Administration → Sites → Manage Sites → maisonbeaulieu → Search Indexes → Rebuild

**5. (Optionnel) SLAS — configurer un IDP hint pour TSOB**

Dans le SLAS Admin UI (https://YOUR-SHORTCODE.api.commercecloud.salesforce.com/shopper/auth-admin/),
vérifier que le client privé <CLIENT_ID_REDACTED> (... a un IDP configuré (hint: "ecom"). 
Ça me permettrait de lookup des profils clients via l'API sans login interactif.

---

Après ça, je suis 100% autonome et je n'aurai plus besoin de rien. Merci !

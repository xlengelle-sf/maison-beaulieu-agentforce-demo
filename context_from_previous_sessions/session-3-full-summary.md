# Session 3 — Comparison, CRM Preferences, Product Expansion, LLM Intent

**Date:** April 9, 2026
**Starting point:** Maison Beaulieu v3-dev (products + A2A experiences, 77 products)
**End point:** Maison Beaulieu v4-dev (v3-stable frozen, v4-dev forked)

---

## Version History

| Version | Directory | Heroku App | URL | Status |
|---------|-----------|------------|-----|--------|
| v1-stable | `app-v1-stable/` | `maison-beaulieu-shop` | ...shop-XXXX... | Frozen |
| v2-stable | `app-v2-stable/` | `maison-beaulieu-v2` | ...v2-XXXX... | Frozen |
| v3-stable | `app-v3-stable/` | `maison-beaulieu-v3` | ...v3-XXXX... | Frozen (session 3 complete) |
| **v4-dev** | **`app-v4-dev/`** | **`maison-beaulieu-v4`** | **https://YOUR-MAISON-BEAULIEU-V4.herokuapp.com/** | **Active workspace** |

---

## What Was Built in Session 3

### Phase 0 — A2A Proxy Fix to LVMH ✅
The A2A Agentforce Proxy was misconfigured to `sic-adeo2` org. Updated all 5 SF config vars to LVMH org:
- `SALESFORCE_SERVER_URL` → `YOUR_ORG.my.salesforce.com`
- `SALESFORCE_AGENT_ID` → `0XxXXXXXXXXXXXXXXX`
- Agent API (session-based) returns 404 on SDO org — confirmed limitation

### Phase 1 — Product Comparison Feature ✅

**Apex:** `MaisonBeaulieuProductCompare` invocable action — fuzzy name matching (exact → contains → reverse contains → token overlap scoring)

**Backend (server.js):**
- `callSfCompare(p1Name, p2Name)` calls Apex via REST
- `generateComparisonNarrative(p1, p2, history)` uses Claude Sonnet for elegant comparison prose (max 600 chars)
- Comparison intent detection (later replaced by LLM classifier — see Phase 6)

**Frontend (app.js + style.css):**
- SSE event `type: 'comparison'` with `{product1, product2, narrative}`
- `showComparison()` renders a full-screen overlay: product1 image | descriptors + divider + narrative + divider + descriptors | product2 image
- `closeComparison()` returns to previous product/experience grid (saves `previousState`)
- Responsive layout: stacks vertically on mobile

### Phase 2 — Conversation Context ✅
- `session.history` stores last 10 messages (user + assistant) with `_products` metadata
- Passed to Claude via `messages` parameter for multi-turn awareness
- Email detection scans full conversation history via `extractEmailFromConversation()`

### Phase 3 — Preferences__c Custom Object + Product Enrichment ✅

**Custom Object: `Preferences__c`** (linked to Contact via `Contact__c` lookup)
- `Preference_Style__c` (Long Text) — comma-separated keywords
- `Preference_Fit__c` (Picklist) — ajusté, droit, ample, confort
- `Preference_Size_Top__c` (Picklist) — XS, S, M, L, XL
- `Preference_Size_Pants_Dress__c` (Picklist) — 24-50
- `Preference_Size_Shoes__c` (Text) — US size
- `Preference_Type_Shoes__c` (Multiselect Picklist) — escarpin, derby, mocassin, sneaker, botte, bottine, sandale, mule, ballerine, oxford, brogue, loafer

**Product2 Custom Fields:**
- `Style_Keywords__c` (Long Text), `Fit__c` (Picklist), `Available_Sizes_Top__c` (Text), `Available_Sizes_Pants__c` (Text), `Available_Sizes_Shoes__c` (Text), `Shoe_Type__c` (Text)
- Permission Set `MaisonBeaulieu_ProductFields` created + assigned for FLS
- All 77 original products enriched via `scripts/enrich_products.py`

### Phase 4 — CRM-Aware Recommendations ✅

**Apex `MaisonBeaulieuRecommender` updated:**
- New input: `customerEmail` (optional)
- Lookup chain: Email → Contact → Preferences__c
- Preference boost scoring: +8 per matching style keyword, +5 for matching fit, +10 for matching shoe type
- `isForOther` detection: skips CRM prefs when request is for "mon mari", "my husband", "pour lui", etc.
- New outputs: `customerName`, `preferencesApplied`
- New style categories: `champetre`, `casual_chic`, `artisanal`, `nature`, `marin` + expanded `boheme`, `casual`, `summer`, `winter`

**Test Contact:** Caroline Martin
- Email: `test.customer@example.com` | Phone: `0600000000` | Title: Art Director | Paris, France
- Preferences: style=chic,decontracte,elegant,raffine,feminin,romantique,sophistique,parisien,boheme,champetre,floral,artisanal,casual-chic,naturel,printanier | fit=ajusté | top=S | pants=36 | shoes=US 7 | shoe_type=escarpin,bottine,ballerine

### Phase 5 — 50 New Casual-Chic Products ✅

Inspired by Sessun, Sézane, Balzac Paris. **Total catalog: 127 products.**
- 26 Womens RTW: linen dresses (Luberon, Giverny, Bastille, Sauge, Collioure, Rayée, Terracotta, Chemise Lin), blouses (Brodée, Vichy, Marinière, Crochet, Top Lavande), bottoms (Pantalon Large Lin, Jean Droit, Jupe Imprimée, Jupe Boutonnée, Short), outerwear (Veste Lin Oversize, Gilet Maille, Cardigan Mohair, Veste Jean, Pull Marinière, Trench Léger, Combinaison Lin, Pull Alpaga)
- 6 Womens Shoes: Espadrilles Compensées, Sandales Tressées, Babies Vernies, Sneakers Cuir Blanc, Bottines Daim Camel, Mocassins Dorés
- 6 Bags: Panier Osier, Cabas Toile, Sac Seau Cuir Miel, Pochette Raphia, Bandoulière Olive, Cabas Lin Brodé
- 8 Accessories: Chapeau Paille, Foulard Floral, Collier Coquillages, Ceinture Tressée, Créoles Or, Lunettes Écaille, Bandeau Soie, Bracelet Émail
- 2 Fragrances: Jardin Sauvage, Lin Blanc
- 2 Home: Nappe Lin Lavé, Bougie Figuier Méditerranée

### Phase 6 — LLM Intent Classification (architecture change) ✅

**Replaced ALL keyword-based intent detection** with a single Claude Haiku call.

**Before:** ~120 lines of fragile keyword matching, regex patterns, accent handling, fallbacks → false positives ("preferences" matched "prefer"), ambiguities unresolved.

**After:** One `classifyIntent(message, conversationHistory)` function that sends conversation context + known product names to Claude Haiku and receives `{intent, product1, product2}` JSON.

**5 intents supported:**
- `products` → new product search
- `experiences` → experience search (A2A delegation)
- `both` → products + experiences
- `comparison` → compare two specific products (+ name extraction/resolution)
- `refine` → re-personalize with email/preferences (treated as products with CRM signal)

**Cost:** ~$0.001 per message (Haiku, 150 tokens max). **Reliability:** zero false positives across all test scenarios.

### Phase 7 — UI: Header Icons + Basket ✅
- Account icon (SVG person) + Shopping Bag icon (SVG bag with counter) in header
- Functional "Add to Bag" button in product detail → increments counter + toast notification
- Toast notification system for all actions

### Phase 8 — Bug Fixes ✅

| Bug | Root Cause | Fix |
|-----|-----------|-----|
| Comparison false positive on "preferences" | `"prefer"` in keyword list matched `"preferences"` | Replaced with LLM classifier (Phase 6) |
| Husband outfit returned feminine items | Caroline's CRM prefs boosted unisex items above men's | `isForOther` flag skips CRM prefs for "mon mari", "husband", etc. |
| Claude invented "wine tasting in Reims" | No constraint on experience hallucination | Stricter prompt: "ONLY reference experiences from the list — NEVER invent" |
| Accent mismatch "soirée" ≠ "soiree" | `String.includes()` fails with accents | LLM classifier handles accents natively |
| "ces deux premiers" not resolved | No referential comparison support | LLM classifier resolves indirect references from product history |
| "husband" not in gender signals | Only "for my husband" (phrase) was listed | Added standalone "husband", "mari", "wife" to signals |

### Phase 9 — Image Audit & Fixes ✅

- Bottines Pigalle: hiking boots → elegant ankle boots
- Mocassins Dorés Canal Saint-Martin: black boots → gold metallic loafers
- Robe Lin Luberon: streetwear runway → flowing summer dress
- Tourism agent: 2CV and Bateau Mouche had duplicate/broken images → all unique and verified
- Full audit of 127 products: 0 broken URLs, 6 remaining cross-category duplicates (acceptable for demo)

---

## Infrastructure Reference

### 6 Heroku Apps
| App | Role | Region | URL |
|-----|------|--------|-----|
| `maison-beaulieu-shop` | v1 frozen | EU | ...shop-XXXX... |
| `maison-beaulieu-v2` | v2 frozen | EU | ...v2-XXXX... |
| `maison-beaulieu-v3` | v3 frozen | EU | ...v3-XXXX... |
| `maison-beaulieu-v4` | **v4 active** | EU | **https://YOUR-MAISON-BEAULIEU-V4.herokuapp.com/** |
| `a2a-agentforce-proxy` | A2A ↔ Agentforce proxy | US | YOUR-A2A-PROXY.herokuapp.com |
| `mb-tourism-a2a-agent` | Tourism A2A agent | EU | YOUR-TOURISM-AGENT.herokuapp.com |

### Salesforce Org (LVMH)
- **Org ID:** `00DXXXXXXXXXXXXXXX`
- **Username:** `your-org-user@example.com`
- **Instance:** `https://YOUR_ORG.my.salesforce.com`
- **Agent:** Maison Beaulieu Personal Shopper (API: `Maison_Beaulieu_Shopper`, ID: `0XxXXXXXXXXXXXXXXX`)
- **Products:** 127 (77 original + 50 casual-chic)
- **Custom Objects:** Preferences__c (linked to Contact)
- **Apex Classes:** MaisonBeaulieuRecommender, MaisonBeaulieuProductCompare, MaisonBeaulieuCatalogOverview, MaisonBeaulieuProductSearch, MaisonBeaulieuRecommendLook
- **Permission Set:** MaisonBeaulieu_ProductFields (FLS for Product2 + Preferences__c custom fields)
- **Test Contact:** Caroline Martin (test.customer@example.com, ID: 003XXXXXXXXXXXXXXX)

### Config Vars (v4)
Same as v3: `AGENT_MODE`, `ANTHROPIC_API_KEY`, `SF_INSTANCE_URL`, `SF_CONSUMER_KEY`, `SF_CONSUMER_SECRET`, `A2A_PROXY_URL`, `A2A_PROXY_KEY`

### Local Paths
- `/Users/xlengelle/Code/shopper-agent/app-v4-dev/` — active development
- `/Users/xlengelle/Code/shopper-agent/app-v3-stable/` — frozen backup
- `/Users/xlengelle/Code/shopper-agent/tourism-a2a-agent/` — tourism A2A agent
- `/Users/xlengelle/Code/shopper-agent/a2a-proxy-fork/` — proxy source

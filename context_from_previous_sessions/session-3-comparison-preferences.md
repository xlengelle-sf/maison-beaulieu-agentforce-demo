# Session 3 — Product Comparison + CRM Preferences Integration

**Date:** April 9, 2026
**Starting point:** Maison Beaulieu v3-dev (products + A2A experiences)
**Goals:** Product comparison, conversation context, CRM preferences, personalized recommendations

---

## Phase 0 — Proxy Org Fix ✅ DONE

### Issue
The A2A Agentforce Proxy was configured to use `sic-adeo2` org instead of LVMH.

### Fix Applied
Updated all Heroku config vars on `a2a-agentforce-proxy`:
- `SALESFORCE_SERVER_URL` → `YOUR_ORG.my.salesforce.com`
- `SALESFORCE_CLIENT_ID` → LVMH connected app key
- `SALESFORCE_CLIENT_SECRET` → LVMH connected app secret
- `SALESFORCE_AGENT_ID` → `0XxXXXXXXXXXXXXXXX` (Maison Beaulieu Personal Shopper)
- `SALESFORCE_CLIENT_EMAIL` → `your-org-user@example.com`

### Verified
- A2A delegation to tourism-curator: ✅ working
- v3 app → Salesforce Apex recommender: ✅ working (5 products returned)
- Agent API (session-based): ❌ 404 on SDO org (known limitation)

### Architecture Implication
The Agent API is NOT available on this SDO org. We continue with the hybrid approach:
- **Salesforce Apex** handles product data (recommender, search, catalog)
- **Claude** handles narrative generation, comparison text, conversation context
- **Node.js** maintains conversation history (`session.history`)

---

## Phase 1 — Product Comparison Feature

### Spec
**User flow:**
1. User asks for recommendations → gets product grid
2. User asks "compare product A vs product B" in natural language
3. Backend detects comparison intent from message + conversation context
4. Backend fetches both products from Salesforce (by name match)
5. Claude generates comparison narrative
6. Frontend shows comparison overlay

### Backend Changes (server.js)

#### New: Comparison intent detection
```javascript
function detectComparisonIntent(message, conversationHistory) {
  // Check for comparison keywords + 2 product name references
  // Uses conversation history to resolve product names
  // Returns: { isComparison: true, product1Name, product2Name } or { isComparison: false }
}
```

#### New: Apex action `MaisonBeaulieuProductCompare`
Invocable action that takes 2 product names/IDs and returns detailed info for both.

#### New: Claude comparison prompt
System prompt specifically for generating comparison prose between 2 luxury products.

### Frontend Changes (app.js + style.css)

#### New SSE event: `type: 'comparison'`
```json
{
  "type": "comparison",
  "product1": { ...full product data },
  "product2": { ...full product data },
  "narrative": "comparison text from Claude"
}
```

#### New overlay: `showComparison(product1, product2, narrative)`
Layout (horizontal on desktop):
```
┌──────────┬───────────────────────────────────────────────────┬──────────┐
│          │  Product 1 Name              [$price]  (left-aligned)  │          │
│ Product1 │  Product 1 Description                            │ Product2 │
│  Image   │  ─────────────────────────────────────────────── │  Image   │
│          │     Comparison Narrative (centered)                │          │
│          │  ─────────────────────────────────────────────── │          │
│          │              Product 2 Name  [$price] (right-aligned) │          │
│          │              Product 2 Description                │          │
└──────────┴───────────────────────────────────────────────────┴──────────┘
                              [✕ Close]
```
- Close button returns to the previous product/experience grid (not reset)
- Responsive: stacks vertically on mobile

---

## Phase 2 — Conversation Context

### Current State
- `session.history` stores last 10 messages (user + assistant)
- Passed to Claude via `messages` parameter
- Claude sees the conversation but Apex doesn't

### Enhancement
- Pass conversation summary as context to Apex invocable actions
- Use conversation history for comparison intent resolution (name matching)
- No Agent API session needed (not available on SDO)

---

## Phase 3 — Preferences__c Custom Object

### Object: `Preferences__c`
- Lookup to Contact (Contact__c)
- Fields:
  - `Preference_Style__c` (Long Text) — comma-separated keywords: décontracté, chic, noir, élégant, romantique, sportif, bohème, minimaliste, classique, audacieux, sophistiqué, raffiné
  - `Preference_Fit__c` (Picklist) — ajusté, droit, ample, confort
  - `Preference_Size_Top__c` (Picklist) — XS, S, M, L, XL
  - `Preference_Size_Pants_Dress__c` (Picklist) — 24, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 46, 48, 50
  - `Preference_Size_Shoes__c` (Text) — US size (e.g. "7", "8.5")
  - `Preference_Type_Shoes__c` (Picklist) — escarpin, derby, mocassin, sneaker, botte, bottine, sandale, mule, ballerine, oxford, brogue, loafer

### Product2 Enrichment
Add custom fields to Product2:
- `Style_Keywords__c` (Long Text) — same keyword vocabulary as preferences
- `Fit__c` (Picklist) — ajusté, droit, ample, confort
- `Available_Sizes_Top__c` (Text) — comma-separated: "XS,S,M,L,XL"
- `Available_Sizes_Pants__c` (Text) — comma-separated: "36,38,40,42"
- `Shoe_Type__c` (Picklist) — same as preference shoe types
- `Available_Sizes_Shoes__c` (Text) — comma-separated US sizes

### Data Population
All 77 products enriched with coherent style keywords, fits, sizes.

---

## Phase 4 — CRM-Aware Recommendations

### Flow
1. User provides email in conversation
2. Backend detects email pattern, queries Contact + Preferences__c
3. Preferences passed to Apex recommender as additional input
4. Scoring adjusted: +bonus for matching style keywords, fit, available sizes
5. Claude narrative mentions personalization

### Apex Changes
- `MaisonBeaulieuRecommender`: new optional input `customerEmail`
- If email found → lookup Contact → Preferences__c
- Score bonus: +10 per matching style keyword, +5 for matching fit
- Filter: only show products with matching available sizes

### Test Contact
- Name: Caroline Martin
- Email: test.customer@example.com
- Phone: 06 03 48 04 75
- Preferences: style=chic,décontracté,élégant,raffiné | fit=ajusté | size_top=S | size_pants=36 | shoes=7 | shoe_type=escarpin,ballerine,bottine

---

## Status Tracker

| Phase | Status | Notes |
|-------|--------|-------|
| 0. Proxy fix | ✅ DONE | Config vars updated to LVMH, delegation verified |
| 1. Comparison | ✅ DONE | Apex MaisonBeaulieuProductCompare + backend routing + Claude narrative + frontend overlay |
| 2. Context | ✅ DONE | session.history (10 msgs) passed to Claude; comparison uses history for product name resolution |
| 3. Preferences__c | ✅ DONE | Object deployed, 7 fields, FLS via PermSet, 77 products enriched with style/fit/size data |
| 4. CRM Reco | ✅ DONE | Apex updated with customerEmail + preference boost scoring; Caroline Martin test contact created; email detection in server.js; personalized narrative + badge in frontend |

## End-to-End Test Results (April 9, 2026)

| Test | Result | Details |
|------|--------|---------|
| Generic "elegant dress for evening" | ✅ | No customer, no prefs, standard scoring |
| With email "test.customer@example.com" | ✅ | Caroline Martin recognized, prefs applied, scores boosted |
| Comparison accented names "comparer la robe fleurie giverny et la robe brodée collioure" | ✅ | Accent normalization via stripAccents(NFD), intent=comparison detected |
| Comparison referential "ces deux premiers modèles" | ✅ | Takes first 2 products from last recommendation |
| A2A experiences delegation | ✅ | Tourism curator returns capsules via proxy (pointed to LVMH) |
| New vocab "floral dress for countryside brunch" + Caroline's email | ✅ | Robe Fleurie Giverny scores 110 (champetre+floral+boheme prefs match) |

## Product Catalog Expansion (50 new products)

Added 50 casual-chic feminine products inspired by Sessun/Sézane/Balzac Paris:
- 26 Womens RTW: linen dresses, floral prints, marinières, crochet tops, wide pants, denim, knitwear, outerwear
- 6 Womens Shoes: espadrilles, sandales tressées, Mary Jane, sneakers cuir, bottines daim, mocassins dorés
- 6 Bags: panier osier, cabas toile, sac seau cuir miel, pochette raphia, bandoulière olive, cabas lin brodé
- 8 Accessories: chapeau paille, foulard floral, collier coquillages, ceinture tressée, créoles or, lunettes écaille, bandeau soie, bracelet émail
- 2 Fragrances: Jardin Sauvage, Lin Blanc
- 2 Home: nappe lin lavé, bougie figuier

Style vocabulary expanded: champêtre, campagne, bucolique, floral, liberty, imprimé, broderie, crochet, artisanal, folk, vintage, rétro, lin, naturel, écru, terracotta, sauge, olive, miel, camel, marin, marinière, rayure, breton, casual-chic, effortless

**Total products: 127** (77 original + 50 new)

## Comparison Bug Fix

### Bug 1: Accent mismatch (session 3a)
Root cause: "soirée" != "soiree" in String.includes().
Fix: `stripAccents()` using `String.normalize('NFD')` + diacritical mark stripping.
Also added: referential comparison ("ces deux premiers"), expanded French regex patterns, last-resort fallback.

### Bug 2: Re-curation on comparison (session 3b)
Root cause: `setState('loading')` triggered unconditionally in sendMessage(), hiding product grid.
Fix: Moved setState('loading') from sendMessage() to the `source` SSE handler, only for non-comparison intents.
Comparison SSE sends only `source` + `comparison` events (no text, no products).

### Bug 3: Comparison visual style (session 3b)
Root cause: Custom `.comparison-overlay` with different design from product detail.
Fix: Reuse `.product-detail` class for comparison overlay, same layout/typography. 3-column: product1 image+meta | narrative | product2 image+meta.

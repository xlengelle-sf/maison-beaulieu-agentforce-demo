# Session 4 — Customer Care / Case Creation Feature

**Date:** April 9, 2026
**Starting point:** Maison Beaulieu v4-dev (products + A2A + comparison + CRM prefs + LLM intent, 127 products)
**End point:** Maison Beaulieu v4-dev with Customer Care Case Creation
**Heroku:** `maison-beaulieu-v4` — https://YOUR-MAISON-BEAULIEU-V4.herokuapp.com/

---

## What Was Built in Session 4

### Phase 1 — Salesforce Apex: MaisonBeaulieuCaseCreator ✅

**New Apex Class:** `MaisonBeaulieuCaseCreator` (Invocable Action)

**Input fields:**
- `customerEmail` (required) — used to find or create Contact
- `subject` (required) — case subject
- `description` (required) — full case description
- `productName` (optional) — appended to description
- `orderReference` (optional) — appended to description
- `preferredResolution` (optional) — appended to description
- `priority` (optional) — defaults to "Medium"

**Logic:**
1. Find existing Contact by email, or create new one (LastName = email prefix)
2. Create Case record: ContactId, Subject, Description, Origin='Web - Personal Shopper', Status='New'
3. Send branded confirmation email via `Messaging.SingleEmailMessage`
   - Sender display name: "Maison Beaulieu"
   - Subject: "Maison Beaulieu — Your request has been registered [Case #XXXXX]"
   - Body: Elegant text with case number, request summary, promise of follow-up

**Output:** caseNumber, caseId, emailSent (boolean), errorMessage

**Deployed via:** `sf project deploy start --target-org LVMH` (Deploy ID: `0AfKa00000hUYZvKAO`)

### Phase 2 — Intent Classification: `customer_care` ✅

**Updated `classifyIntent()` in server.js** — added 6th intent:
- `customer_care` → complaint, defect, return, repair, refund, quality problem, damaged item, broken item, wrong size, exchange, warranty, missing order, late delivery, dissatisfaction with a purchase
- Takes priority over other intents when a problem/complaint is clearly expressed
- Uses existing Claude Haiku classifier (no additional cost)

### Phase 3 — Backend: Customer Care Conversation Engine ✅

**Architecture: 2-step flow** (to avoid Heroku 30s HTTP timeout)

**Step 1 — `POST /api/customer-care`** (conversation + qualification)
- Accepts: `{ message, sessionId, careHistory[] }`
- Uses **Claude Haiku** for fast, empathetic, qualifying conversation
- Claude system prompt guides qualification: email → issue → product → order ref → preferred resolution
- When Claude has enough info, returns `{ action: 'ready_to_create', message, caseData }` with structured JSON
- Otherwise returns `{ action: 'converse', message }` to continue the conversation

**Step 2 — `POST /api/create-case`** (SF API call only)
- Accepts: `{ caseData }` from step 1
- Calls `callSfCreateCase()` → Apex REST `MaisonBeaulieuCaseCreator`
- Returns: `{ success, caseNumber, caseId, emailSent }`

**Why 2 steps:** Session 3's first attempt used a single endpoint (Claude Sonnet + SF API in one call). This exceeded Heroku's 30-second timeout on the second test. Splitting into conversation (fast, Haiku ~2-3s) + case creation (SF only, ~10-15s) resolved the issue.

### Phase 4 — Frontend: Customer Care Popin ✅

**Trigger:** When main chat detects `customer_care` intent, SSE sends `type: 'customer_care_trigger'` event. Frontend opens the popin overlay, automatically sends the initial message.

**Popin Design** (matching luxury brand language of product detail & comparison overlays):
- Full-screen overlay with `backdrop-filter:blur(20px)` on warm beige background
- Header: gold ornaments ✦ + serif title "Customer Care" + subtitle "We are here to assist you"
- Chat thread: user messages (dark bubbles, right-aligned) / agent messages (light bubbles, left-aligned)
- Typing indicator: italic "typing..." bubble during API calls
- Input row: rounded input + circular send button (matches main chat design)
- Close button ✕ top-right

**Case Confirmation Screen:**
- Replaces chat thread after successful case creation
- Gold checkmark icon in circle
- "Your request has been registered" in serif
- Case number displayed in gold
- Email confirmation status
- Salesforce/Agentforce attribution badge
- Toast notification: "Case #XXXXX created successfully"

**Key behaviors:**
- Main page content stays intact behind the overlay (no state change)
- Escape key closes the overlay
- Conversation history (`careHistory[]`) maintained and sent with each message
- Email detection scans both care history AND main session history

### Phase 5 — Bug Fix: Heroku 30s Timeout ✅

| Bug | Root Cause | Fix |
|-----|-----------|-----|
| Case creation times out on 2nd attempt | Claude Sonnet (~5-15s) + SF API (~10-30s+) exceeded Heroku's 30s HTTP timeout | Split into 2 endpoints: Haiku conversation (fast) + separate SF-only case creation |
| Model too slow for care conversation | Claude Sonnet overkill for empathetic qualification | Switched to Claude Haiku — 3-5x faster, sufficient quality for qualification |

---

## Architecture Summary

```
User types complaint in main chat
        │
        ▼
classifyIntent() → "customer_care"
        │
        ▼
SSE event: customer_care_trigger → Frontend opens popin
        │
        ▼
Popin conversation loop:
  POST /api/customer-care
    → Claude Haiku qualifies (email, issue, product, resolution)
    → Returns { action: 'converse' } or { action: 'ready_to_create', caseData }
        │
        ▼ (when ready)
  POST /api/create-case
    → callSfCreateCase() → Apex REST MaisonBeaulieuCaseCreator
    → Contact lookup/create + Case insert + Email send
    → Returns { caseNumber, emailSent }
        │
        ▼
Popin shows confirmation screen with case number + Salesforce badge
```

---

## Files Modified

| File | Changes |
|------|---------|
| `server.js` | Added `customer_care` intent to classifier, `POST /api/customer-care` endpoint, `POST /api/create-case` endpoint, `callSfCreateCase()` function |
| `public/app.js` | Added `openCare()`, `closeCare()`, `sendCareMessage()`, `sendCareMessageText()`, `showCaseConfirmation()`, `addCareMsg()`, `removeCareTyping()`, SSE handler for `customer_care_trigger`, care state variables |
| `public/index.html` | Added Customer Care overlay HTML (popin with chat thread, input, confirmation screen) |
| `public/style.css` | Added `.care-*` CSS classes (overlay, messages, input, confirmation, responsive) |
| `force-app/.../MaisonBeaulieuCaseCreator.cls` | New Apex invocable action (Contact + Case + Email) |
| `force-app/.../MaisonBeaulieuCaseCreator.cls-meta.xml` | Apex class metadata |

---

## Infrastructure Reference (updated)

### Salesforce Org (LVMH)
- **Apex Classes (6 total):** MaisonBeaulieuRecommender, MaisonBeaulieuProductCompare, MaisonBeaulieuCatalogOverview, MaisonBeaulieuProductSearch, MaisonBeaulieuRecommendLook, **MaisonBeaulieuCaseCreator** ← NEW
- **Test Cases created:** #00001368, #00001369 (test contact: test.customer@example.com → Caroline Martin)

### Heroku Deploys (v4)
| Version | Deploy | Description |
|---------|--------|-------------|
| v16 | `173f617` | feat: customer care case creation with popin overlay (single endpoint — had timeout issue) |
| v17 | `3ffc7b6` | fix: split case creation to avoid Heroku 30s timeout, use Haiku for speed |

### Key Learnings
- **Heroku 30s timeout is non-negotiable** — any endpoint combining LLM call + external API call risks exceeding it. Always split long operations into separate HTTP calls.
- **Claude Haiku is sufficient for conversational qualification** — no need for Sonnet when the task is structured question-asking. Haiku is 3-5x faster and ~10x cheaper.
- **2-step case creation pattern**: Step 1 = LLM qualifies and extracts structured data → Step 2 = separate endpoint does the SF API call. This pattern is reusable for any LLM + external API flow on Heroku.
- **SSE for intent routing works well** — the main chat SSE stream can trigger frontend overlays (comparison, customer care) without changing the page state.

### 6 Intents Now Supported
| Intent | Trigger | Handler |
|--------|---------|---------|
| `products` | Product recommendations | SF Apex Recommender + Claude narrative |
| `experiences` | Experience recommendations | A2A Tourism Agent via proxy |
| `both` | Products + experiences | Combined flow |
| `comparison` | Compare two products | SF Apex Compare + Claude narrative |
| `refine` | Email/preferences update | Same as products with CRM signal |
| `customer_care` | After-sales complaint/issue | Care popin → Claude Haiku qualification → SF Case creation |

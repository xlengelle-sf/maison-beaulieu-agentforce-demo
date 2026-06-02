# Scripts — `scripts/`

One-off utilities used to seed and maintain the demo org. **None of these run at request time** —
they're operational tools you invoke by hand. Two kinds: Python (REST against the org) and `.apex`
(run via `sf apex run --file <f> --target-org LVMH`).

> ⚠️ **Credentials**: the Python scripts have the LVMH org Consumer Key/Secret hardcoded at the top
> (Client Credentials flow), and `b2cc_import.py` has a B2C Commerce WebDAV key. Treat them as
> secret-bearing. Before sharing this repo externally, scrub them or move to env vars. They are
> kept inline here only because it's a throwaway demo org.

## Python (run with `python3 scripts/<name>.py`)

| Script | What it does | How |
|--------|-------------|-----|
| `create_50_products.py` | Adds 50 casual-chic products + repairs bad images | Gets a Client-Credentials token, then PATCHes/creates `Product2` rows via REST `sobjects` |
| `enrich_products.py` | Backfills custom fields (style keywords, fit, sizes) on existing products | Token → `PATCH /sobjects/Product2/<id>` per product |
| `fix_all_images.py` | One-pass cleanup of duplicate/broken product images | Token → PATCH `Image_URL__c` with verified URLs |
| `b2cc_import.py` | v5 experiment: pushes the catalog into **B2C Commerce** | Builds Demandware XML, uploads via WebDAV (stdlib only). Tied to the SFCC sandbox, not the storefront runtime |

All Python scripts are stdlib-only (`urllib`, `json`) — no `pip install` needed. The token helper
is copy-pasted across them; that's fine for one-offs.

## Apex (`sf apex run --file scripts/<name>.apex --target-org LVMH`)

| Script | What it does |
|--------|-------------|
| `create_contact.apex` | Creates/updates the test Contact **Caroline Martin** (`test.customer@example.com`, Art Director, Paris) used for CRM personalization demos |
| `grant_fls.apex` | **Fixes the FLS trap.** Creates Permission Set `MaisonBeaulieu_ProductFields`, grants `FieldPermissions` on all 6 Product2 custom fields, assigns it to the integration user. Run this immediately after deploying custom fields, or the API reads `null`. |
| `update_caroline_prefs.apex` | Sets Caroline's `Preferences__c.Preference_Style__c` to an expanded accent-free style vocabulary (chic, decontracte, elegant, raffine, feminin, romantique…) so personalization has rich keywords to match |

## Typical first-time setup order
1. `sf project deploy start --source-dir force-app --target-org LVMH` (classes + fields + object)
2. `sf apex run --file scripts/grant_fls.apex --target-org LVMH` ← do this right after step 1
3. `python3 scripts/create_50_products.py` then `enrich_products.py` then `fix_all_images.py`
4. `sf apex run --file scripts/create_contact.apex --target-org LVMH`
5. `sf apex run --file scripts/update_caroline_prefs.apex --target-org LVMH`

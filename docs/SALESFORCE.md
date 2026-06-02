# Salesforce metadata — `force-app/`

Everything that lives in the **LVMH** org (alias `LVMH`, org `00DXXXXXXXXXXXXXXX`, SDO). The backend
reaches these via Client Credentials OAuth + the REST Invocable Actions API — **not** the native
Agent API (which 404s on SDO). The Agentforce agent `Maison_Beaulieu_Shopper` (`0XxXXXXXXXXXXXXXXX`,
AiAuthoringBundle/AgentScript) calls the same Apex actions from its subagents.

```
force-app/main/default/
├── classes/        4 Apex Invocable action classes (+ -meta.xml)
└── objects/
    ├── Product2/fields/        6 custom fields added to standard Product2
    └── Preferences__c/         custom CRM object + 7 fields
```

## Apex classes (each is an `@InvocableMethod`)

### `MaisonBeaulieuRecommender.cls` — product recommendation engine
Invocable label *"Recommend Maison Beaulieu Products"*. Input: customer request (NL), optional
category/budget/count, optional email. **How it works:**
- Queries active `MB-%` Product2 rows with the custom fields.
- If an email is supplied, looks up the `Contact` + child `Preferences__c` for CRM personalization.
- Detects **occasion / style / gender** from the request text, then scores every product with
  **cumulative multi-keyword scoring** (more matching keywords = higher score), with gender as a
  hard filter. CRM preferences *boost* matching products rather than override gender.
- Returns: products JSON, count, summary, detected occasion/style/gender, customer name,
  `preferencesApplied` flag.

### `MaisonBeaulieuProductCompare.cls` — two-product fetch for comparison
Invocable *"Compare Maison Beaulieu Products"*. Takes two product names; resolves each via a
cascade: exact lowercase match → `contains` → reverse-contains → token-overlap scoring (best
score wins). Returns both product objects (+ found flags). The narrative is written by Claude in
the backend, not here.

### `MaisonBeaulieuProductDetail.cls` — single-product detail + deeplink (v6 focus)
Invocable *"View Maison Beaulieu Product Detail"*. **Three-pass fuzzy match** because Product2
names are stored **without accents**:
1. `LIKE %raw%` on Name (user typed exactly),
2. `LIKE %normalized%` on Name (accent-stripped — `normalize()` maps é→e, ç→c, etc.),
3. token fallback (`tokenize()` drops stopwords/articles, matches each token ≥3 chars on
   Name OR Short_Description, first matching token wins).

Builds the **frontend deeplink** `https://YOUR-MAISON-BEAULIEU-APP.herokuapp.com/?product=<ProductCode>`
(URL-encoded). ProductCode is used (not the SF Id) so links stay short, branded, and stable.
Also composes a family-based **tagline** the LLM can restyle. Returns productJson + productUrl +
tagline + status.

> ⚠️ If you fork to v7, the `FRONTEND_BASE` constant in this class is hardcoded — update it, or the
> agent will deeplink to the v6 dyno.

### `MaisonBeaulieuCaseCreator.cls` — after-sales case + email
Invocable *"Create Maison Beaulieu Case"*. Upserts the `Contact` by email (creates if missing),
builds a structured Case description from the qualified fields, `insert`s the `Case`, re-queries
for its `CaseNumber`, and sends a branded confirmation email. Returns caseNumber/caseId/emailSent.

## Custom fields

**On `Product2`** (6): `Style_Keywords__c`, `Fit__c`, `Shoe_Type__c`, and three availability
fields `Available_Sizes_Top__c` / `Available_Sizes_Pants__c` / `Available_Sizes_Shoes__c`.
Plus standard-ish custom fields referenced in SOQL but provisioned in-org: `Short_Description__c`,
`Image_URL__c`, `Item_MSRP__c`.

**`Preferences__c`** (custom object, master-detail-ish to Contact via `Contact__c`): `Preference_Style__c`,
`Preference_Fit__c`, `Preference_Size_Top__c`, `Preference_Size_Pants_Dress__c`,
`Preference_Size_Shoes__c`, `Preference_Type_Shoes__c`. This is what powers CRM personalization.
Test record: **Caroline Martin** (`test.customer@example.com`, Contact `003XXXXXXXXXXXXXXX`).

## Deploy
```bash
sf project deploy start --source-dir force-app --target-org LVMH
```

## Known gotchas (hard-won)
- **FLS trap:** deploying a custom field can succeed while the API user reads `null` — Field-Level
  Security isn't auto-granted. Fix immediately with `scripts/grant_fls.apex` (Permission Set with
  FieldPermissions, assigned to the integration user). See `docs/SCRIPTS.md`.
- **Agent-referenced Apex can't be PATCHed** via Tooling API. To redeploy a class an active agent
  uses, either `sf project deploy` (CLI handles deps) or the **MetadataContainer pattern**
  (MetadataContainer → ApexClassMember with the existing class Id + new Body → ContainerAsyncRequest
  `IsCheckOnly=false` → poll → delete container). The latter completes in 1–4 s for one class.
- **Names stored without accents** ("Robe Soiree Etoilee"). This is intentional — all matching is
  accent-insensitive. Don't "fix" the data; you'd break the match passes.
- Non-String Apex outputs (Boolean/Integer) consumed by AgentScript must be declared `object` with
  a `complex_data_type_name` in the `.agent` file (not relevant to these REST callers, but relevant
  if you wire these actions back into the agent).

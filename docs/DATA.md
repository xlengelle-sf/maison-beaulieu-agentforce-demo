# Data — `catalog.json`

The **local product catalog**: a flat JSON array of **77 products** for the fictional Maison
Beaulieu house. It is the fallback/offline data source — the frontend's initial grid and any flow
that runs when Salesforce creds are absent read from here. When the org is reachable, the live
`Product2` data (queried by the Apex actions) takes over and is richer (custom fields, CRM).

## Shape
Each entry:
```json
{
  "name": "Robe Soiree Etoilee",
  "code": "MB-WD-001",
  "category": "Womens Ready-to-Wear",
  "description": "Robe longue en soie duchesse bleu nuit ...",
  "shortDescription": "Robe longue soie duchesse brodee or",
  "imageUrl": "https://images.unsplash.com/...",
  "price": 4200
}
```

> Names are **accent-free** ("Robe Soiree Etoilee"), matching how they're stored in `Product2`.
> This is deliberate and the reason all matching code is accent-insensitive. See `docs/SALESFORCE.md`.

## Categories (77 total)
| Count | Category | Code prefix (`MB-XX-###`) |
|------:|----------|------|
| 15 | Mens Ready-to-Wear | `MM` |
| 15 | Accessories | `AC` |
| 14 | Womens Ready-to-Wear | `WD` |
| 10 | Bags | `BA` |
| 7 | Womens Shoes | `WS` |
| 6 | Mens Shoes | `MS` |
| 6 | Home | `HM` |
| 4 | Fragrances | `PF` |

Codes follow `MB-<prefix>-<nnn>` (e.g. `MB-WD-001`). The `MB-%` prefix is what the Apex SOQL filters
on, and the `code` is what the v6 deeplink (`?product=MB-WD-001`) carries.

## Relationship to Salesforce
- `catalog.json` `code` ↔ `Product2.ProductCode`
- `imageUrl` ↔ `Product2.Image_URL__c`
- `price` ↔ `Product2.Item_MSRP__c`
- `shortDescription` ↔ `Product2.Short_Description__c`
- `category` ↔ `Product2.Family`

The Python seeding scripts (`scripts/`) are what pushed/enriched this data into the org; if you edit
the catalog, re-run them to keep the org in sync (or vice-versa).

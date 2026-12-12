# Data contract and safety boundaries

CSV is UTF-8 with header from `data/normalized_template.csv`. One row represents one product and optionally one seller/pack/date observation; repeated product IDs require consistent product metadata. Use a namespace prefix for IDs to avoid collisions across sources.

- `external_id`, `brand`, `manufacturer`, `composition`, `form`, `route`, `release`, `source` are required. `source_url` is mandatory for real records; `offer_url` can override it for prices. URLs are provenance, not independent verification.
- `composition`: explicit ingredient name + numeric strength, e.g. `Paracetamol 650 mg`; use `+` between ingredients. Liquid format example `Ingredient 20 mg/5 ml`. Supported units: g, mg, mcg/ug/µg. Do not normalize salts to bases or infer missing values. Unsupported compositions are stored but unmatched.
- `form`: tablet, capsule, oral solution, oral suspension (or unknown/other, which cannot match). `route`: oral only for matching. `release`: immediate, extended, delayed, controlled; unknown blocks matching. Explicit release metadata required even for liquids.
- `generic`, `demo`, `reviewed`: boolean. Only fictional records may have demo=true; real rows require independent review, `reviewed=true`, and explicit `--curated` import. Later uncurated imports revoke review on the affected product. Do not claim clinical validation.
- `seller`, `price`, `pack_units`, `observed_at`, `kind`: required together when price present. Price positive INR, <=2 decimals. `pack_units` positive integer. Date ISO YYYY-MM-DD, not future. Kind `demo`, `historical`, `mrp`, `authorized`; demo only with fictional products. Offers deduplicated by product/seller/date/pack; conflicting kind rejected. Input must use actual product-specific pack counts.
- `offer_url`: source of dated offer (falls back to catalogue source URL). No live price guarantee.

Real-data ingest is deliberately offline and operator controlled. No prescription records or patient information belongs in the CSV. The importer uses a transaction and rolls back on validation errors. Latest observations per seller/pack/type are shown; historical price data is retained.

## Scaling and governance

Add authenticated reviewer workflow, immutable source snapshots, audit trail, migrations, source rights tracking, date freshness rules, batch-specific alert mapping, provider API contracts and independent pharmacist evaluation before public release. Use a distinct test database. No automated substitution or purchasing.

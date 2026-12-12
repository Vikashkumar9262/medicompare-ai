# Growing catalogue and PIN availability

Apply after `medicompare-photo-flow-fix.zip`. No changes to the original Kaggle CSV, fitted joblib artifact, existing environment, or OCR weights.

## Missing medicines

After confirming the full label and clicking Compare prices, the interface invokes `POST /api/photo-search/discover` for a label without a selected catalogue reference. The server checks a normalized brand prefix across the existing index. If absent, it uses the already configured DDGS search provider. A usable HTTPS search result with the exact normalized brand tokens in its title is saved to `data/processed/discovered_medicines.sqlite3`. This is only a lexical web lead, not confirmation that a medicine exists or has the claimed formulation. The ingredient and manufacturer fields are the user-checked label, not source-verified. No OCR image, full OCR text or PIN is stored in this extension. Repeating the same normalized brand, manufacturer, recorded ingredients and form updates a single entry; distinct conflicting formulations remain separate. Typed exact brand searches display previous discoveries separately from the local retrieval candidates. The endpoint `GET /api/photo-search/discoveries?brand=...` also exposes these pending entries.

The extension is deliberately not merged into `real_catalog.joblib` or into the alternatives engine. A pharmacist must independently check the complete manufacturer label, strength basis, route, release, pack and evidence before any future promotion to an approved catalogue. There is no approval interface in this patch. The existing historical comparisons remain unverified leads. No price is extracted or stored for a discovery from search snippets.

## Availability

`POST /api/photo-search/availability` accepts the same confirmed-label payload as `/compare-label`, plus `pin` (six-digit string) and optional `candidate_id` (from current comparison). It does not transmit the PIN to external search engines. An absent feed returns `not_configured` and unknown stock. The optional local file `data/processed/authorized_availability.json` is read for each request. Populate only using a licensed/authorized data provider with verified permission. Store no patient information. There is no public upload endpoint, automated vendor integration, or fake data.

Start from `docs/authorized_availability.template.json`, copy it to `data/processed/authorized_availability.json`, and populate two arrays using the following fields. Empty arrays mean no available data. Use atomic replacement when refreshing the file.

- `offers`: `pin` (string), `brand`, `manufacturer`, `ingredients` (array of full `Ingredient (strength)` strings), `dosage_form` (`tablet`, `capsule`, `injection`), `seller`, `pack` (exact package), `stock` (`in_stock`, `out_of_stock`, `unknown`), `price` (INR or null), `delivery_fee` (INR or null), `delivery_date` (YYYY-MM-DD or null), `observed_at` (timezone-aware ISO timestamp), `source_url` (HTTPS). Include only operator-verified exact product and location snapshots. These are not independently verified by the app; entries older than 24 hours and mismatched products/PINs are excluded. Total is shown only if both price and delivery fee are supplied. Product name and manufacturer must match; unknown manufacturer returns no offers. Pack prices may differ by pack, so compare like packages only. No inferred stock or ETA.
- `pharmacies`: `pin`, `name`, `address`, `license_number`, `license_source_url` (HTTPS), optional `phone`. Populate from an independently verified official/authorized directory. These are same-PIN records, not nearest-distance results; licence validity is not independently checked by the software. No stock is inferred from a pharmacy's existence.

Jan Aushadhi links lead to the official centre locator and product/MRP portal. They do not imply stock. For Jan Aushadhi inventory, an authorized store snapshot is required, just as for other sellers.

Keep this app local until authentication, operator data validation, abuse prevention, privacy/retention, clinical review and provider permissions are implemented. The existing DDGS integration is best-effort, not an official inventory API.

# MediCompare AI

**Medicine formulation catalogue matching and price intelligence — research prototype.**

A FastAPI + React application for comparing documented active ingredients, strength, dosage form, route and release characteristics; comparing dated prices across sellers and brands; and evaluating ML models offline. It does not sell, prescribe, or recommend medicine substitutions. Same composition does not establish bioequivalence or therapeutic equivalence. Consult a doctor or pharmacist before changing any prescribed medicine.

## Quick start (Windows PowerShell, from repository root)

Prerequisites: Python 3.11/3.12, Node.js 22, Git. No PostgreSQL, GPU or API key required for local demo.

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

If Python 3.12 is unavailable, use `python -m venv .venv` with Python 3.11/3.12. In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173. Backend docs: http://127.0.0.1:8000/docs. Search `Paracetamol`, select `Demo Para A`, enter 30 cost units. Expect 3 candidate products, with reference prices from two fictional sellers. Try `Demo Unknown` to verify the review gate. All included prices/brand names are synthetic and clearly labeled, not actual offers.

## Docker alternative

```powershell
docker compose up --build -d
docker compose ps
```

Uses PostgreSQL, Redis, Celery worker, FastAPI, Nginx-hosted React. Same browser URLs as above. Use either local terminals or Docker, not both simultaneously. Docker configuration uses local-development credentials and loopback-bound ports. No deployment authentication is implemented; do not expose this build to the public internet.

## Import real data

1. Get a permitted dataset or authorized feed. The included `data/normalized_template.csv` defines the schema. Map the source columns yourself; do not guess missing strength, dosage form, salt, route or release type. A row may use `unknown` for metadata not known. See `docs/data-contract.md`.
2. Save as `data/raw/normalized.csv`. Import with `python -m pipelines.ingest_medicines data/raw/normalized.csv`. Real records are unreviewed by default and will not be grouped as matches.
3. Only after qualified independent verification, import reviewed rows with `--curated` (and `reviewed=true` in those rows). This flag is a local operator assertion, not automatic pharmacist approval. Do not set it indiscriminately.
4. Disable the demo toggle in the frontend to see real records. If using Docker, run `docker compose exec api python -m pipelines.ingest_medicines data/raw/normalized.csv` instead.

Sources to evaluate for permission and provenance (no automated scraping is included):
- A-Z Medicine Dataset of India: https://www.kaggle.com/datasets/shudhanshusingh/az-medicine-dataset-of-india
- PMBI product list: https://www.pmbi.co.in/ProductList.aspx
- NPPA Pharma Sahi Daam: https://nppaipdms.gov.in/NPPA/PharmaSahiDaam/searchMedicine
- RxNorm API: https://lhncbc.nlm.nih.gov/RxNav/APIs/RxNormAPIs.html (US-oriented terminology)
- CDSCO alerts: https://www.cdsco.gov.in/opencms/opencms/en/Notifications/Alerts

These are leads from the project specification, not verified live integrations or redistribution licenses. Historical catalogue prices, MRP and authorized price observations are distinct, explicitly labeled types. Prices are not current quotes; no stock/delivery data is included. Savings compare whole packages against the cheapest observed reference offer of the same price type, exclude delivery/coupons, and may compare observations from different dates. No liquid-volume savings are calculated. Units are a financial input, not a dosage recommendation.

## OCR (optional)

Install Tesseract OCR on your machine and set `TESSERACT_CMD` in `.env` if it is not on PATH. Docker includes Tesseract. The scanner accepts PNG/JPEG/WebP up to 5 MB and 12 megapixels; OCR text is editable, must be manually confirmed, and never automatically selects medicine. The application does not save uploaded images, but upload middleware can temporarily spool files; do not upload personal medical information. No clinical image interpretation.

## ML and DL experiments

```powershell
python -m pip install -r requirements-ml.txt
python -m machine_learning.preprocessing data/demo_catalog.csv "para 650"
python -m machine_learning.evaluate data/evaluation_demo.csv
```

Training scripts require independently labeled pair data and genuine historical price series. The supplied demo evaluation pairs are fixtures, not evidence of real-world performance. See `docs/ml.md` for commands and data formats. Optional local NLP models require `requirements-nlp.txt`; no model weights are bundled. Model scores never override the strict catalogue gate.

## API

| Endpoint | Function |
|---|---|
| GET /health | Health |
| GET /api/medicines?q=...&demo=true | Brand/ingredient search |
| GET /api/medicines/{id} | Product detail |
| GET /api/alternatives/{id}?units=30 | Exact catalogue candidates and normalized offers |
| GET /api/prices/{id} | Dated observations |
| GET /api/analytics?demo=true | Counts |
| POST /api/scanner | Multipart `file`, OCR |
| GET /api/assistant/{id} | Deterministic catalogue explanation |

## Implementation status

- Implemented: search, exact formulation checks, review gating, demo isolation, pack/unit prices, savings, history, analytics, generic labels, source/date fields, CSV ingestion, optional OCR, deterministic source-grounded explanations, experimental training/evaluation scripts, tests, Docker and CI configuration.
- Not yet integrated: authorized live pharmacy APIs, direct PMBI/NPPA/CDSCO automatic imports, regulator alert matching, authentication, rate limiting, public production deployment, pgvector, MLflow, trained Siamese/BioBERT/Sentence-BERT models, model-based online search, LLM/RAG, Playwright tests. Celery task is manual, not scheduled; no real historical feed is bundled.
- The exact matching implementation deliberately supports only explicit oral tablets/capsules/solutions/suspensions, limited strength units, explicit release types, and preserves salt qualifiers. It rejects ambiguous strings rather than inferring equivalence. Real clinical or pharmacist validation remains necessary.

## GitHub

Create an empty `medicompare-ai` repository in GitHub (no README), then:

```powershell
git init
git add .
git commit -m "Build medicine catalogue and price comparison MVP"
git branch -M main
git remote add origin https://github.com/Vikashkumar9262/medicompare-ai.git
git push -u origin main
```

Do not commit personal data, proprietary datasets, credentials or model artifacts. No open-source license is assigned until you choose one; external datasets have their own terms.

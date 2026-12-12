# Real catalogue + photo recognition v2

Use the original Kaggle CSV from https://www.kaggle.com/datasets/shudhanshusingh/az-medicine-dataset-of-india after reviewing its license and source terms. Do not commit the dataset or model. No demo data is used for the retrieval index; the original v1 tests retain their isolated fixtures. Run from the project root.

```powershell
python -m pip install -r requirements-dev.txt
python -m machine_learning.real_catalog "data/raw/A_Z_medicines_dataset_of_India.csv" --evaluate 100
```

The model fits character n-gram TF-IDF on catalogue names and retrieves via sparse cosine similarity. The training command requires at least 10,000 eligible entries; discontinued/unknown-status rows are excluded. Its optional noisy-text benchmark is closed-catalogue retrieval, not validation on real photos. The historical price is not a current offer. The CSV has no reliable complete route or release fields, so the new UI only shows unverified identical-composition-text research leads. Existing v1 verified matching endpoints are unchanged.

Install Tesseract OCR separately on Windows (e.g. from the Windows installer linked in Tesseract docs). In `.env`, set `DEMO_SEED=false`, `TESSERACT_CMD=C:/Program Files/Tesseract-OCR/tesseract.exe` and optionally `BRAVE_SEARCH_API_KEY=...` (https://brave.com/search/api/; provider charges/limits may apply). Restart backend after editing. Search uses a fixed HTTPS provider URL and only the selected catalogue record, not user photos. No API key is sent to frontend. Web search returns links and unverified snippets; no actual pharmacy feed or automatically verified prices. No live search if API key is missing. For public deployments add authentication, per-user rate limits and privacy/security review.

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
# separate terminal
cd frontend
npm install
npm run dev
```

Photo benchmark: create `data/validation/photos.csv` with `image_path,record_id`, paths relative to the manifest, and independently checked Kaggle IDs. Use `OUT_OF_CATALOGUE` for confirmed absent medicines. Use unique photos, multiple lighting conditions, visually similar different-strength products and unreadable strips. No patient details. Then run:

```powershell
python -m machine_learning.evaluate_photos data/validation/photos.csv
```

Report top-1, Recall@5, MRR@5, OCR errors and out-of-catalogue candidate frequency; retrieval candidates are never automatically confirmed. The benchmark must use actual photos; the Kaggle CSV is not a photo dataset. The model cannot reliably detect unseen products without additional validation; always allow manual rejection.

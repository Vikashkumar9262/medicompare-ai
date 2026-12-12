# Offline ML experiments

## Formulation matching

CSV fields: `a_composition,a_form,a_route,a_release,b_composition,b_form,b_route,b_release,label,group`. Label 1 means catalogue formulation metadata match (not therapeutic equivalence). Groups must isolate formulation families and source duplicates across splits. Have independent reviewers establish ground truth; do not generate all labels from the matching rule and then claim model performance. Include hard negatives and uncertain examples (exclude uncertainty from binary evaluation; track review rate separately).

```powershell
python -m machine_learning.train_matcher data/raw/labeled_pairs.csv
python -m machine_learning.evaluate data/raw/heldout_pairs.csv
```

XGBoost training uses a grouped holdout; precision, recall, F1 and confusion matrix are reported. For real evaluation, reserve a separate unseen external validation set. `data/evaluation_demo.csv` is only a small synthetic regression fixture.

## Price model and anomalies

Use normalized CSV observations with one product, one seller, one pack size, one price kind and at least 40 distinct dates for forecasting (20 for exploratory anomaly detection). Do not mix MRP and sale prices. Forecast is a one-observation-ahead experiment, not a daily forecast unless data is daily. No future features, chronological holdout, naive last-price baseline.

```powershell
python -m machine_learning.train_price_model data/raw/history.csv PRODUCT_ID "Seller" 10
python -m machine_learning.anomaly_detection data/raw/history.csv PRODUCT_ID "Seller" 10
```

## Deep learning

`SiameseNetwork` is a PyTorch encoder with cosine output. To train it, generate a vocabulary using training pairs only, vectorize both texts, use cosine embedding or binary contrastive loss, validate on held-out groups and measure precision/recall. The class is provided, but a trained checkpoint and end-to-end trainer are not bundled.

`semantic_search.rank` and `medicine_ner.extract` accept local model directories. Install `requirements-nlp.txt` and obtain licensed model weights; NER requires a model fine-tuned for your entity labels. Retrieval models must never decide clinical interchangeability. OCR uses Tesseract rather than the originally proposed PaddleOCR. Measure CER/WER on consented, de-identified labelled images.

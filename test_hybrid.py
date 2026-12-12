from rapidfuzz import fuzz
from machine_learning.real_catalog import load, retrieve, norm
from time import perf_counter

model = load()

print("Indexed medicines:", len(model["records"]))

# Brand text extracted by PaddleOCR.
# Confirm against the package before using it.
brand = "Hydrolink-100"

start = perf_counter()

candidates = retrieve(brand, model, k=100)

ranked = []

for record in candidates:

    name = norm(record["name"])
    query = norm(brand)

    tfidf_score = record["retrieval_score"]

    fuzzy_score = fuzz.ratio(
        query,
        name
    ) / 100

    hybrid_score = (
        0.40 * tfidf_score +
        0.60 * fuzzy_score
    )

    ranked.append({
        **record,
        "fuzzy_score": round(fuzzy_score, 4),
        "hybrid_score": round(hybrid_score, 4)
    })

ranked.sort(
    key=lambda x: x["hybrid_score"],
    reverse=True
)

print("\n========== HYBRID RETRIEVAL ==========")

for rank, record in enumerate(ranked[:5], 1):

    print("\nRank:", rank)
    print("Name:", record["name"])
    print("Manufacturer:", record["manufacturer"])
    print("Composition:", record["composition"])
    print("TF-IDF:", record["retrieval_score"])
    print("RapidFuzz:", record["fuzzy_score"])
    print("Hybrid score:", record["hybrid_score"])

print("\n========== EXACT BRAND CHECK ==========")

query = norm(brand)

exact = [
    r for r in model["records"]
    if norm(r["name"]) == query
    or norm(r["name"]).startswith(query + " ")
]

if not exact:
    print("No exact brand-strength prefix found in the index.")
    print("Live web research or manual review required.")
else:
    for r in exact:
        print(r["id"], r["name"], r["manufacturer"])

print("\nLatency:", round(
    (perf_counter() - start) * 1000, 2
), "ms")

print("Identity remains unconfirmed.")
print("Scores are experimental, not clinical probabilities.")


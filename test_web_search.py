from ddgs import DDGS
from time import perf_counter
import json

query = (
    "Hydrolink 100 Hydrocortisone "
    "Sodium Succinate Injection India"
)

print("Searching:", query)

start = perf_counter()

try:
    results = DDGS().text(
        query,
        region="in-en",
        max_results=8
    )

    print("\n========== LIVE WEB RESULTS ==========")

    for rank, result in enumerate(results, 1):

        print("\nRank:", rank)
        print("Title:", result.get("title"))
        print("URL:", result.get("href"))
        print("Description:", result.get("body"))

    print("\nTotal results:", len(results))
    print("Latency:", round(perf_counter() - start, 3), "seconds")

    with open(
        "results/web_search_test.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

except Exception as e:
    print("Web search failed:", type(e).__name__, str(e))

print("\nSearch results require independent verification.")


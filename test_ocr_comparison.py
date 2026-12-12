from pathlib import Path
from time import perf_counter
from dotenv import load_dotenv

load_dotenv(Path("D:/med/.env"))

from paddleocr import PaddleOCR
from deep_learning.medicine_ocr import extract_text
from machine_learning.real_catalog import load, retrieve

image = Path("D:/pic1.jpeg")

if not image.exists():
    raise FileNotFoundError(image)

print("Loading medicine catalogue...")
model = load()

print("Indexed medicines:", len(model["records"]))

# ==========================================
# TESSERACT OCR
# ==========================================

print("\n========== TESSERACT OCR ==========")

start = perf_counter()
tesseract_text = extract_text(image.read_bytes())
tesseract_time = perf_counter() - start

print(tesseract_text)
print("Latency:", round(tesseract_time, 3), "seconds")

# ==========================================
# PADDLE OCR
# ==========================================

print("\n========== LOADING PADDLE OCR ==========")

start = perf_counter()

ocr = PaddleOCR(
    lang="en",
    device="cpu",
    enable_mkldnn=False,
    use_doc_orientation_classify=True,
    use_doc_unwarping=False,
    use_textline_orientation=True
)

print("Initialization:", round(perf_counter() - start, 3), "seconds")

start = perf_counter()

results = ocr.predict(input=str(image))

lines = []
filtered_lines = []

print("\n========== PADDLE OCR TEXT ==========")

for result in results:

    for text, score in zip(
        result["rec_texts"],
        result["rec_scores"]
    ):

        score = float(score)

        print(f"{score:.4f} | {text}")

        lines.append(text)

        if score >= 0.80:
            filtered_lines.append(text)

paddle_time = perf_counter() - start

paddle_text = "\n".join(lines)
filtered_text = "\n".join(filtered_lines)

print("\nPaddleOCR inference:", round(paddle_time, 3), "seconds")

# ==========================================
# MEDICINE RETRIEVAL COMPARISON
# ==========================================

def search(label, text):

    print("\n" + "=" * 70)
    print(label)
    print("=" * 70)

    if not text.strip():
        print("No readable text")
        return

    start = perf_counter()

    candidates = retrieve(text, model, k=5)

    latency = perf_counter() - start

    for rank, record in enumerate(candidates, 1):

        print(
            rank,
            record["name"],
            "| Score:",
            record["retrieval_score"]
        )

        print("Manufacturer:", record["manufacturer"])
        print("Composition:", record["composition"])

    print("Retrieval latency:", round(latency * 1000, 2), "ms")


search("TESSERACT RETRIEVAL", tesseract_text)

search("PADDLE OCR RETRIEVAL", paddle_text)

search("FILTERED PADDLE OCR RETRIEVAL", filtered_text)

search(
    "FOCUSED PHARMACEUTICAL QUERY",
    "Hydrocortisone Sodium Succinate Injection 100mg"
)

print("\n========== OCR PERFORMANCE ==========")
print("Tesseract:", round(tesseract_time, 3), "seconds")
print("PaddleOCR:", round(paddle_time, 3), "seconds")

print("\nResults require verification against the original label.")



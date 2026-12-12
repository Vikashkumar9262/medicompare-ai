from pathlib import Path
from time import perf_counter
from tkinter import Tk, filedialog
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")

from machine_learning.real_catalog import load, retrieve
from deep_learning.medicine_ocr import extract_text

root = Tk()
root.withdraw()
root.attributes("-topmost", True)

image_path = filedialog.askopenfilename(
    title="Select Medicine Photograph",
    filetypes=[
        ("Image files", "*.jpg *.jpeg *.png *.webp")
    ]
)

root.destroy()

if not image_path:
    raise SystemExit("No image selected")

path = Path(image_path)

if path.stat().st_size > 5 * 1024 * 1024:
    raise SystemExit("Image exceeds 5 MB")

print("\nSelected image:", path)

print("\nLoading medicine retrieval model...")
model = load()

print("Indexed medicines:", len(model["records"]))

print("\nRunning OCR...")

start = perf_counter()
text = extract_text(path.read_bytes())
ocr_time = perf_counter() - start

print("\n========== OCR TEXT ==========")
print(text)

if not text or not text.strip():
    raise SystemExit("No readable text detected. Try a clearer image.")

start = perf_counter()
results = retrieve(text, model, k=5)
search_time = perf_counter() - start

print("\n========== TOP 5 CANDIDATES ==========")

for rank, record in enumerate(results, 1):
    print("\nRank:", rank)

    for key, value in record.items():
        print(f"{key}: {value}")

print("\n========== PERFORMANCE ==========")
print("OCR latency:", round(ocr_time, 3), "seconds")
print("Retrieval latency:", round(search_time * 1000, 2), "ms")
print("Total latency:", round(ocr_time + search_time, 3), "seconds")

print("\nConfirm medicine identity using the original packaging.")
print("Retrieved candidates are not substitution recommendations.")

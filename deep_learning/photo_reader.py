"""Local PaddleOCR scan, with bounded image size and Tesseract fallback."""
import logging
import os
from functools import lru_cache
from io import BytesIO
from threading import Lock

from deep_learning.medicine_ocr import extract_text

_lock = Lock()
log = logging.getLogger(__name__)

@lru_cache(maxsize=1)
def paddle_engine():
    os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')
    os.environ.setdefault('PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT', 'False')
    from paddleocr import PaddleOCR
    return PaddleOCR(lang='en', device='cpu', enable_mkldnn=False,
                     use_doc_orientation_classify=True, use_doc_unwarping=False,
                     use_textline_orientation=True)

def read_photo(raw):
    from PIL import Image, ImageOps
    import numpy as np
    Image.MAX_IMAGE_PIXELS = 12_000_000
    with Image.open(BytesIO(raw)) as im:
        if im.format not in {'PNG','JPEG','WEBP'} or im.width*im.height > 12_000_000:
            raise ValueError('Unsupported image or size')
        image = ImageOps.exif_transpose(im).convert('RGB')
        image.thumbnail((2200, 2200))
        # PaddleOCR expects BGR arrays, matching its OpenCV input convention.
        bgr = np.ascontiguousarray(np.asarray(image)[:,:,::-1])
    if os.getenv('PHOTO_OCR_ENGINE','paddle').lower() != 'tesseract':
        try:
            with _lock:
                results = paddle_engine().predict(input=bgr)
                lines = [str(t).strip() for r in results for t,s in zip(r['rec_texts'],r['rec_scores']) if float(s)>=0.80 and str(t).strip()]
            if lines:
                return '\n'.join(lines)[:4000], 'paddleocr'
        except Exception as exc:
            log.warning('PaddleOCR failed (%s); using local Tesseract fallback', type(exc).__name__)
    return extract_text(raw), 'tesseract'

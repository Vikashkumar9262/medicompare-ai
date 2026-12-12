from fastapi import APIRouter,File,UploadFile,HTTPException
from starlette.concurrency import run_in_threadpool
from deep_learning.medicine_ocr import extract_text
router=APIRouter(prefix='/api/scanner',tags=['OCR'])
@router.post('')
async def scan(file:UploadFile=File(...)):
    try:
        data=await file.read(5*1024*1024+1)
        if len(data)>5*1024*1024: raise HTTPException(413,'Image exceeds 5 MB')
        if file.content_type not in {'image/png','image/jpeg','image/webp'}: raise HTTPException(415,'PNG, JPEG or WebP required')
        try: text=await run_in_threadpool(extract_text,data)
        except ImportError: raise HTTPException(503,'OCR dependencies not installed')
        except Exception: raise HTTPException(422,'OCR failed. Check image and Tesseract installation.')
        return {'text':text,'confirmed':False,'notice':'OCR may be wrong. Review every character and search manually. Images are not saved by the application. Avoid uploading personal information.'}
    finally: await file.close()

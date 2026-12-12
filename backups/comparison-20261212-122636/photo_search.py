import os
from urllib.parse import urlparse
from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from starlette.concurrency import run_in_threadpool
import httpx
from machine_learning.real_catalog import load, retrieve, lookup
from deep_learning.medicine_ocr import extract_text
router=APIRouter(prefix='/api/photo-search',tags=['Real catalogue photo retrieval'])

def model():
    try: return load()
    except FileNotFoundError: raise HTTPException(503,'Real catalogue not fitted. Run python -m machine_learning.real_catalog with your Kaggle CSV.')

@router.get('/status')
def status():
    try: a=load()
    except FileNotFoundError:return {'ready':False,'web_enabled':bool(os.getenv('BRAVE_SEARCH_API_KEY'))}
    return {'ready':True,'records':len(a['records']),'fitted_at':a['fitted_at'],'web_enabled':bool(os.getenv('BRAVE_SEARCH_API_KEY'))}

@router.get('/retrieve')
def search(q:str=Query(...,min_length=2,max_length=4000)):
    return {'candidates':retrieve(q,model()),'notice':'Retrieval scores are text similarity, not identification confidence. Confirm against package.'}

@router.post('/scan')
async def scan(file:UploadFile=File(...)):
    try:
        if file.content_type not in {'image/jpeg','image/png','image/webp'}:raise HTTPException(415,'JPEG, PNG or WebP required')
        raw=await file.read(5*1024*1024+1)
        if len(raw)>5*1024*1024:raise HTTPException(413,'Image exceeds 5 MB')
        a=await run_in_threadpool(model)
        try: text=await run_in_threadpool(extract_text,raw)
        except Exception:raise HTTPException(422,'OCR failed: check image and local Tesseract setup')
        candidates=await run_in_threadpool(retrieve,text,a)
        return {'text':text,'candidates':candidates,'notice':'Review OCR and choose the exact package identity. Image is processed locally and not saved.'}
    finally:await file.close()

@router.post('/web/{record_id}')
def web(record_id:str):
    a=model();r=lookup(a,record_id)
    if r is None:raise HTTPException(404,'Unknown catalogue ID')
    key=os.getenv('BRAVE_SEARCH_API_KEY')
    if not key:raise HTTPException(503,'Set BRAVE_SEARCH_API_KEY in .env and restart backend')
    # Send only catalogue fields after explicit user action, never photo or OCR text.
    queries=[('Product identity',f"{r['name']} {r['manufacturer']} India medicine composition price"[:350])]
    if r['composition']:queries.append(('Composition research',' '.join(r['composition'])+' India medicine brand formulation price'))
    results=[];failed=[]
    with httpx.Client(timeout=12,follow_redirects=False) as client:
        for kind,q in queries:
            try:
                response=client.get('https://api.search.brave.com/res/v1/web/search',params={'q':q[:350],'count':8,'country':'IN','search_lang':'en'},headers={'X-Subscription-Token':key,'Accept':'application/json'});response.raise_for_status()
                for item in response.json().get('web',{}).get('results',[]):
                    url=item.get('url','');parsed=urlparse(url)
                    if parsed.scheme not in {'https','http'} or not parsed.hostname:continue
                    results.append({'group':kind,'title':str(item.get('title',''))[:300],'snippet':str(item.get('description',''))[:700],'url':url,'domain':parsed.hostname})
            except (httpx.HTTPError,ValueError,TypeError):failed.append(kind)
    return {'record':r,'results':results,'failed_queries':failed,'notice':'Search-index results are unverified leads, not confirmed current prices or safe substitutes. Check manufacturer labels and consult a pharmacist. Missing route or release information blocks verified matching.'}

@router.get('/composition/{record_id}')
def composition(record_id:str,limit:int=Query(20,ge=1,le=50)):
    a=model();r=lookup(a,record_id)
    if r is None:raise HTTPException(404,'Unknown catalogue ID')
    # Text grouping only. Do not infer release/form/route from incomplete CSV.
    key=tuple(sorted(x.strip().casefold() for x in r['composition']))
    hits=[]
    if key:
        for c in a['records']:
            if c['id']!=r['id'] and tuple(sorted(x.strip().casefold() for x in c['composition']))==key:
                hits.append(c)
                if len(hits)>=limit:break
    return {'records':hits,'status':'unverified_research_leads','notice':'Identical recorded composition strings only; missing or unverified dosage form, route, release and bioequivalence. Do not switch medicines based on this list.'}

# Open-world research: no catalogue ID required. Only manually confirmed label
# text is sent to the search provider; never send the image or full OCR output.
from pydantic import BaseModel, Field
import re
import unicodedata

class LabelResearch(BaseModel):
    brand: str = Field(min_length=2, max_length=100)
    details: str = Field(default='', max_length=160)


def label_key(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    text = re.sub(r'(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)', ' ', text)
    return tuple(re.findall(r'[a-z0-9]+', text))


@router.post('/web-label')
def web_label(body: LabelResearch):
    brand = ' '.join(body.brand.split())
    details = ' '.join(body.details.split())
    tokens = label_key(brand)
    if not tokens or not any(c.isalpha() for c in brand):
        raise HTTPException(422, 'Enter a readable brand name from the package')
    # A token prefix is a lexical check, not proof of product identity.
    try:
        a = load()
    except FileNotFoundError:
        a = None
    matches = None if a is None else sum(
        label_key(r['name'])[:len(tokens)] == tokens for r in a['records']
    )
    key = os.getenv('BRAVE_SEARCH_API_KEY')
    result = {'brand': brand, 'details': details, 'catalogue_prefix_matches': matches,
              'results': [], 'web_status': 'not_configured',
              'notice': 'Unverified search leads only. A lexical match does not establish identity. Verify the actual label and complete formulation with a pharmacist. No live price or substitution is verified.'}
    if not key:
        return result
    query = f'"{brand.replace(chr(34), "")}" {details} India medicine manufacturer composition'[:350]
    try:
        with httpx.Client(timeout=12, follow_redirects=False) as client:
            response = client.get('https://api.search.brave.com/res/v1/web/search',
                params={'q': query, 'count': 8, 'country': 'IN', 'search_lang': 'en'},
                headers={'X-Subscription-Token': key, 'Accept': 'application/json'})
            response.raise_for_status()
            for item in response.json().get('web', {}).get('results', []):
                url = item.get('url', '')
                parsed = urlparse(url)
                if parsed.scheme not in {'http', 'https'} or not parsed.hostname:
                    continue
                result['results'].append({'title': str(item.get('title', ''))[:300],
                    'snippet': str(item.get('description', ''))[:700], 'url': url,
                    'domain': parsed.hostname})
        result['web_status'] = 'ok'
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        result['web_status'] = 'unavailable'
    return result

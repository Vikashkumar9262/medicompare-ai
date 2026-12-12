import os
from urllib.parse import urlparse
from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from starlette.concurrency import run_in_threadpool
import httpx
from backend.app.services import free_search
from machine_learning.real_catalog import load, retrieve, lookup
from deep_learning.photo_reader import read_photo
from backend.app.services.photo_review import review_photo
router=APIRouter(prefix='/api/photo-search',tags=['Real catalogue photo retrieval'])

def model():
    try: return load()
    except FileNotFoundError: raise HTTPException(503,'Real catalogue not fitted. Run python -m machine_learning.real_catalog with your Kaggle CSV.')

@router.get('/status')
def status():
    try: a=load()
    except FileNotFoundError:return {'ready':False,'web_enabled':(free_search.enabled() or bool(os.getenv('BRAVE_SEARCH_API_KEY')))}
    return {'ready':True,'records':len(a['records']),'fitted_at':a['fitted_at'],'web_enabled':(free_search.enabled() or bool(os.getenv('BRAVE_SEARCH_API_KEY')))}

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
        try: text,engine=await run_in_threadpool(read_photo,raw)
        except Exception:raise HTTPException(422,'Could not read photo. Try a clearer image.')
        result=await run_in_threadpool(review_photo,text,a)
        return {'text':text,'ocr_engine':engine,**result}
    finally:await file.close()

@router.post('/web/{record_id}')
def web(record_id:str):
    a=model();r=lookup(a,record_id)
    if r is None:raise HTTPException(404,'Unknown catalogue ID')
    key=os.getenv('BRAVE_SEARCH_API_KEY')
    if not key and not free_search.enabled():raise HTTPException(503,'Set WEB_SEARCH_PROVIDER=ddgs or configure Brave and restart backend')
    # Send only catalogue fields after explicit user action, never photo or OCR text.
    queries=[('Product identity',f"{r['name']} {r['manufacturer']} India medicine composition price"[:350])]
    if r['composition']:queries.append(('Composition research',' '.join(r['composition'])+' India medicine brand formulation price'))
    results=[];failed=[]
    if free_search.enabled():
        for kind,q in queries:
            try:
                hits=free_search.search(q)
            except Exception:
                hits=[]
            if not hits:failed.append(kind)
            results.extend(dict(item,group=kind) for item in hits)
        return {'record':r,'results':results,'failed_queries':failed,'notice':'Unverified search leads only. No current price, identity or substitution is verified. Check complete formulation with a pharmacist.'}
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
    if not key and not free_search.enabled():
        return result
    query = f'"{brand.replace(chr(34), "")}" {details} India medicine manufacturer composition'[:350]
    if free_search.enabled():
        try:
            result['results'] = free_search.search(query)
        except Exception:
            result['results'] = []
        result['web_status'] = 'ok' if result['results'] else 'unavailable'
        return result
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

from typing import Literal
from backend.app.services.catalogue_comparison import compare as compare_catalogue

class CompareLabel(BaseModel):
    brand: str = Field(min_length=2, max_length=100)
    manufacturer: str = Field(default='', max_length=160)
    ingredients: list[str] = Field(min_length=1, max_length=12)
    dosage_form: Literal['tablet','capsule','injection']
    release_marked: bool = False
    reference_id: str | None = Field(default=None, max_length=80)
    label_confirmed: Literal[True]

@router.post('/compare-label')
def compare_label(body: CompareLabel):
    if any(len(x)>160 for x in body.ingredients): raise HTTPException(422,'Ingredient text too long')
    try:
        return compare_catalogue(model()['records'], body.ingredients, body.dosage_form,
                                 body.release_marked, body.reference_id, body.brand, manufacturer=body.manufacturer)
    except ValueError as e:
        raise HTTPException(422,str(e))

@router.post('/compare-label/web')
def comparison_web(body: CompareLabel):
    from backend.app.services.catalogue_comparison import key as composition_key
    if any(len(x)>160 for x in body.ingredients) or not composition_key(body.ingredients):
        raise HTTPException(422,'Enter complete ingredient strengths before searching')
    queries = [('Original product', body.brand+' '+body.manufacturer+' India medicine price'),
               ('Composition research', ' '.join(body.ingredients)+' '+body.dosage_form+' India medicine brand price')]
    results=[]; failed=[]
    if not free_search.enabled():
        return {'results':[], 'web_status':'not_configured', 'notice':'Set WEB_SEARCH_PROVIDER=ddgs for optional research.'}
    for group,query in queries:
        try: hits=free_search.search(query)
        except Exception: hits=[]
        if not hits: failed.append(group)
        results.extend(dict(hit,group=group) for hit in hits)
    return {'results':results,'web_status':'ok' if results else 'unavailable','failed_queries':failed,
            'notice':'Search leads only. The linked products, full formulations, prices and availability have not been verified.'}

from backend.app.services import marketplace_search

class MarketplaceLabel(CompareLabel):
    candidate_id: str | None = Field(default=None, max_length=80)

@router.post('/marketplaces')
def marketplaces(body: MarketplaceLabel):
    # Validate the confirmed label; only permit a candidate returned by the existing comparison engine.
    from backend.app.services.catalogue_comparison import key as composition_key
    if body.release_marked or any(len(x)>160 for x in body.ingredients) or not composition_key(body.ingredients):
        raise HTTPException(422,'Check the full label and formulation before researching listings')
    brand, manufacturer, ingredients = body.brand, body.manufacturer, body.ingredients
    if body.candidate_id:
        try:
            comparison = compare_catalogue(model()['records'], body.ingredients, body.dosage_form,
                body.release_marked, body.reference_id, body.brand, manufacturer=body.manufacturer)
        except ValueError as e:
            raise HTTPException(422,str(e))
        record = next((r for r in comparison['records'] if str(r['id'])==body.candidate_id), None)
        if not record:
            raise HTTPException(422,'Choose a candidate from the current comparison results')
        brand, manufacturer, ingredients = record['name'], record['manufacturer'], record['composition']
    return marketplace_search.search_sellers(brand, manufacturer, ingredients, body.dosage_form)

from backend.app.services import discovery_store, pin_availability

@router.get('/discoveries')
def discoveries(brand: str = Query(..., min_length=2, max_length=100)):
    return {'records':discovery_store.find(brand),'notice':'Previously found web leads; not verified medicine records.'}

@router.post('/discover')
def discover(body: CompareLabel):
    from backend.app.services.catalogue_comparison import key as composition_key
    if any(len(x)>160 for x in body.ingredients) or not composition_key(body.ingredients):
        raise HTTPException(422,'Enter complete ingredient strengths')
    brand=body.brand.strip(); prefix=label_key(brand)
    if not prefix or not any(c.isalpha() for c in brand):raise HTTPException(422,'Enter a readable brand')
    if any(label_key(r['name'])[:len(prefix)]==prefix for r in model()['records']):
        return {'status':'catalogue_prefix_found','record':None,'results':[]}
    cached=discovery_store.find(brand)
    if not free_search.enabled():return {'status':'not_configured','record':None,'results':[],'previous':cached}
    query=f'"{brand.replace(chr(34), "")}" {body.manufacturer} {" ".join(body.ingredients)} {body.dosage_form} India medicine'
    try: hits=free_search.search(query)
    except Exception:hits=[]
    record=discovery_store.save(brand,body.manufacturer,body.ingredients,body.dosage_form,hits)
    return {'status':'saved_for_review' if record else 'no_matching_web_title','record':record,'results':hits,'previous':cached,
            'notice':'Only lexical brand leads; complete ingredients and manufacturer are from the user label, not verified by web evidence. Never used for automatic substitutions.'}

class PinLabel(MarketplaceLabel):
    pin: str = Field(pattern=r'^[1-9][0-9]{5}$')

@router.post('/availability')
def availability(body: PinLabel):
    from backend.app.services.catalogue_comparison import key as composition_key
    if body.release_marked or not composition_key(body.ingredients) or any(len(x)>160 for x in body.ingredients):raise HTTPException(422,'Check full formulation')
    brand, manufacturer, ingredients=body.brand,body.manufacturer,body.ingredients
    if body.candidate_id:
        try: comparison=compare_catalogue(model()['records'],body.ingredients,body.dosage_form,body.release_marked,body.reference_id,body.brand,manufacturer=body.manufacturer)
        except ValueError as e:raise HTTPException(422,str(e))
        r=next((r for r in comparison['records'] if str(r['id'])==body.candidate_id),None)
        if not r:raise HTTPException(422,'Choose a candidate from the comparison')
        brand,manufacturer,ingredients=r['name'],r['manufacturer'],r['composition']
    return pin_availability.availability(body.pin,brand,manufacturer,ingredients,body.dosage_form)

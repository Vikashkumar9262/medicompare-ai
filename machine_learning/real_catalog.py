"""Fit a text retrieval index from the original Kaggle CSV; never seed demo records."""
import argparse, csv, json, re, hashlib, random, unicodedata
from pathlib import Path
from functools import lru_cache
from datetime import datetime, timezone
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'models/real_catalog.joblib'
SOURCE = 'https://www.kaggle.com/datasets/shudhanshusingh/az-medicine-dataset-of-india'
REQUIRED = {'id','name','price(₹)','Is_discontinued','manufacturer_name','type','pack_size_label','short_composition1','short_composition2'}

def norm(s):
    return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(s)).casefold(),flags=re.UNICODE))

def read_catalog(path):
    records=[]; seen=set(); skipped=0
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        missing=REQUIRED-set(reader.fieldnames or [])
        if missing: raise ValueError(f'Not the required Kaggle schema; missing {sorted(missing)}')
        for r in reader:
            if not r['id'] or not (r['name'] or '').strip() or r['id'] in seen or (r['Is_discontinued'] or '').strip().lower() not in {'false','0','no'}:
                skipped+=1; continue
            if re.match(r'^demo\b',r['name'],re.I): skipped+=1; continue
            seen.add(r['id'])
            try:
                price=float(r['price(₹)']); price=price if np.isfinite(price) and price>=0 else None
            except (ValueError,TypeError): price=None
            composition=[r[k].strip() for k in ('short_composition1','short_composition2') if r[k] and r[k].strip().lower() not in {'','nan','none','null'}]
            records.append({'id':r['id'],'name':r['name'].strip(),'manufacturer':(r['manufacturer_name'] or '').strip(),'category':(r['type'] or '').strip(),'pack':(r['pack_size_label'] or '').strip(),'composition':composition,'historical_price':price,'source':SOURCE})
    if not records: raise ValueError('No eligible catalogue rows')
    return records,skipped

def fit(path, out=MODEL, minimum=10000):
    records,skipped=read_catalog(path)
    if len(records)<minimum: raise ValueError(f'Expected real catalogue (at least {minimum} eligible records), got {len(records)}')
    vectorizer=TfidfVectorizer(analyzer='char_wb',ngram_range=(2,4),min_df=2,max_features=120000,dtype=np.float32,sublinear_tf=True)
    matrix=vectorizer.fit_transform(norm(r['name']) for r in records).tocsr()
    with open(path,'rb') as raw: digest=hashlib.file_digest(raw,'sha256').hexdigest()
    artifact={'records':records,'vectorizer':vectorizer,'matrix':matrix,'source':SOURCE,'csv_sha256':digest,'fitted_at':datetime.now(timezone.utc).isoformat()}
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix('.tmp');joblib.dump(artifact,tmp,compress=3);tmp.replace(out)
    return artifact,skipped

@lru_cache(maxsize=1)
def load_version(path, mtime):
    # Only load artifacts built locally by this project, never uploaded joblib files.
    return joblib.load(path)

def load(path=MODEL):
    path=Path(path);return load_version(str(path),path.stat().st_mtime_ns)

def retrieve(text, artifact, k=5):
    lines=[norm(x) for x in str(text)[:4000].splitlines()]
    lines=[x[:200] for x in lines if len(x)>=3 and any(c.isalpha() for c in x)]
    if not lines:return []
    lines=list(dict.fromkeys(lines))[:24]
    vec=artifact['vectorizer'].transform(lines)
    sim=artifact['matrix'] @ vec.T
    # max score across OCR lines, not probability of identity
    scores=sim.max(axis=1).toarray().ravel()
    idx=np.flatnonzero(scores>0)
    if not len(idx):return []
    if len(idx)>k: idx=idx[np.argpartition(scores[idx],-k)[-k:]]
    idx=sorted(idx,key=lambda i:(-scores[i],artifact['records'][i]['id']))
    return [{**artifact['records'][i],'retrieval_score':round(float(scores[i]),4)} for i in idx]

def lookup(artifact, ident):
    return next((r for r in artifact['records'] if r['id']==str(ident)),None)

def corrupt(s,rng):
    if len(s)<4:return s
    i=rng.randrange(1,len(s)-1)
    return s[:i]+s[i+1:] if rng.random()<.5 else s[:i]+s[i+1]+s[i]+s[i+2:]

def evaluate_queries(artifact, queries):
    n=top1=top5=0;rr=0
    for ident, query in queries:
        hits=retrieve(query,artifact);rank=next((i+1 for i,r in enumerate(hits) if r['id']==str(ident)),None)
        n+=1;top1+=rank==1;top5+=rank is not None;rr+=1/rank if rank else 0
    return {'queries':n,'top1':top1/n if n else None,'recall_at_5':top5/n if n else None,'mrr_at_5':rr/n if n else None}

def main():
    p=argparse.ArgumentParser();p.add_argument('csv',type=Path);p.add_argument('--evaluate',type=int,default=100);a=p.parse_args()
    art,skipped=fit(a.csv); print(json.dumps({'indexed':len(art['records']),'excluded':skipped,'source_sha256':art['csv_sha256']},indent=2))
    if a.evaluate>0:
        rng=random.Random(42); sample=rng.sample(art['records'],min(a.evaluate,len(art['records'])))
        print(json.dumps({'evaluation':'synthetically corrupted text queries, closed-catalogue retrieval; NOT photo accuracy',**evaluate_queries(art,((r['id'],corrupt(r['name'],rng)) for r in sample))},indent=2))
if __name__=='__main__':main()

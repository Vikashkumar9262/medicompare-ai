"""Import normalized CSV. Real data is unreviewed unless explicitly curated."""
import csv,argparse
from pathlib import Path
from decimal import Decimal,InvalidOperation
from datetime import date
from sqlalchemy import select
from backend.app.database import Medicine,Offer,SessionLocal,init_db
from backend.app.services.composition_matcher import signature,norm

def yes(s): return norm(s) in {'1','true','yes'}
def ingest(path,db,*,allow_demo=False,curated=False):
    count=0
    with open(path,encoding='utf-8-sig',newline='') as f:
        for i,r in enumerate(csv.DictReader(f),2):
            try:
                required=['external_id','brand','manufacturer','composition','form','route','release','source']
                if any(not r.get(k,'').strip() for k in required): raise ValueError('missing required catalogue field')
                demo=yes(r.get('demo',''))
                if demo and not allow_demo: raise ValueError('demo rows require --demo')
                if not demo and not r.get('source_url','').startswith(('https://','http://')): raise ValueError('real rows require source URL')
                key=r['external_id'].strip()
                m=db.scalar(select(Medicine).where(Medicine.external_id==key))
                if m and m.demo != demo: raise ValueError('demo/real identifier collision')
                if m and any(norm(getattr(m,k)) != norm(r[k]) for k in ('brand','manufacturer','composition','form','route','release')): raise ValueError('product metadata changed; use a new external_id to preserve historical price meaning')
                if not m: m=Medicine(external_id=key); db.add(m)
                for k in required[1:]: setattr(m,k,r[k].strip())
                for k in ('form','route','release'): setattr(m,k,norm(getattr(m,k)))
                m.signature=signature(m.composition,m.form,m.route,m.release)
                m.demo=demo; m.generic=yes(r.get('generic','')); m.reviewed=bool(m.signature and yes(r.get('reviewed','')) and (demo or curated)); m.source_url=r.get('source_url','')
                db.flush()
                if r.get('price','').strip():
                    p=Decimal(r['price']); pack=int(r['pack_units']); observed=date.fromisoformat(r['observed_at'])
                    kind=r.get('kind','').strip(); seller=r.get('seller','').strip()
                    if not p.is_finite() or p<=0 or p>Decimal('9999999999.99') or p!=p.quantize(Decimal('.01')) or pack<1 or pack>100000 or observed>date.today() or kind not in {'demo','historical','mrp','authorized'} or not seller: raise ValueError('invalid offer')
                    if (kind=='demo') != demo: raise ValueError('demo offer mismatch')
                    offer_url=r.get('offer_url','') or m.source_url
                    if not demo and not offer_url.startswith(('http://','https://')): raise ValueError('missing offer provenance')
                    o=db.scalar(select(Offer).where(Offer.medicine_id==m.id,Offer.seller==seller,Offer.observed_at==observed.isoformat(),Offer.pack_units==pack))
                    if o and o.kind!=kind: raise ValueError('offer kind collision')
                    if not o: o=Offer(medicine_id=m.id,seller=seller,observed_at=observed.isoformat(),pack_units=pack); db.add(o)
                    o.price=p; o.kind=kind; o.source_url=offer_url
                count+=1
            except (ValueError,KeyError,InvalidOperation,TypeError) as e:
                db.rollback(); raise ValueError(f'CSV line {i}: {e}') from e
    db.commit(); return count

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('csv'); p.add_argument('--demo',action='store_true'); p.add_argument('--curated',action='store_true',help='Only for independently reviewed, verified formulation metadata'); a=p.parse_args(); init_db()
    with SessionLocal() as db: print(f'Imported {ingest(a.csv,db,allow_demo=a.demo,curated=a.curated)} rows')
if __name__=='__main__': main()

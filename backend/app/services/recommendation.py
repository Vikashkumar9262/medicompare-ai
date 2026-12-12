from .price_comparator import offer_dict,latest_offers
from .safety_validator import eligible,NOTICE
from sqlalchemy import select
from ..database import Medicine

def serialize(m,units=10):
    comparable = m.form in {'tablet','capsule'}
    offers = [offer_dict(o,units,comparable) for o in latest_offers(m)]
    offers.sort(key=lambda x: (x['estimated_total'] if x['estimated_total'] is not None else x['price'],x['seller']))
    return {'id':m.id,'brand':m.brand,'manufacturer':m.manufacturer,'composition':m.composition,'form':m.form,'route':m.route,'release':m.release,'source':m.source,'source_url':m.source_url,'generic':m.generic,'demo':m.demo,'reviewed':m.reviewed,'match_ready':bool(m.signature and m.reviewed),'offers':offers}

def comparison(db,m,units):
    candidates=[]
    if m.signature and m.reviewed:
        rows=db.scalars(select(Medicine).where(Medicine.signature==m.signature,Medicine.id!=m.id,Medicine.demo==m.demo)).all()
        candidates=[serialize(x,units) for x in rows if eligible(m,x)]
    ref=serialize(m,units)
    # Savings only against the same price type, for the requested whole-pack quantity.
    baseline={}
    for o in ref['offers']:
        if o['estimated_total'] is not None:
            baseline[o['kind']]=min(baseline.get(o['kind'],float('inf')),o['estimated_total'])
    for c in candidates:
        for o in c['offers']:
            b=baseline.get(o['kind']); t=o['estimated_total']
            o['estimated_savings']=round(b-t,2) if b is not None and t is not None else None
    candidates.sort(key=lambda x: (min((o['estimated_total'] for o in x['offers'] if o['estimated_total'] is not None),default=float('inf')),x['brand']))
    return {'reference':ref,'candidates':candidates,'notice':NOTICE,'comparison_basis':'Whole packages; excludes shipping and coupons. Historical offers are not live quotes. Liquid pack comparison is disabled.','status':'catalogue_match_only' if ref['match_ready'] else 'manual_review_required'}

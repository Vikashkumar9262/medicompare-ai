from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from math import ceil

def money(x): return float(Decimal(x).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))
def unit_cost(offer): return Decimal(str(offer.price))/offer.pack_units

def offer_dict(o, units=10, compare=True):
    p = Decimal(str(o.price))
    return {'id':o.id,'seller':o.seller,'price':money(p),'pack_units':o.pack_units,'unit_price':money(unit_cost(o)) if compare else None,'requested_units':units,'packages_needed':ceil(units/o.pack_units) if compare else None,'estimated_total':money(p*ceil(units/o.pack_units)) if compare else None,'observed_at':o.observed_at,'kind':o.kind,'source_url':o.source_url,'age_days':(date.today()-date.fromisoformat(o.observed_at)).days}

def latest_offers(m):
    rows = {}
    for o in sorted(m.offers,key=lambda x:(x.observed_at,x.id),reverse=True):
        rows.setdefault((o.seller,o.pack_units,o.kind),o)
    return list(rows.values())

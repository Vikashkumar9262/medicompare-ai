"""Conservative exact-formulation grouping; never clinical substitution."""
import re, json
from decimal import Decimal, InvalidOperation

# Do not erase salts, esters, hydrates or ingredient qualifiers.
ITEM = re.compile(r'([a-z][a-z0-9 ()\-]*?)\s+(\d+(?:\.\d+)?)\s*(mg|mcg|µg|μg|ug|g)\s*(?:/\s*(\d+(?:\.\d+)?)\s*(ml))?', re.I)
FORMS = {'tablet','capsule','oral solution','oral suspension'}
RELEASES = {'immediate','extended','delayed','controlled'}
ROUTES = {'oral'}

def norm(s): return ' '.join(str(s or '').lower().strip().split())
def decstr(x): return format(x.normalize(), 'f')
def signature(composition, form, route, release):
    form, route, release = map(norm, (form, route, release))
    if form not in FORMS or route not in ROUTES or release not in RELEASES: return None
    parts = re.split(r'\s*[+;]\s*', norm(composition))
    items = []
    try:
        for part in parts:
            m = ITEM.fullmatch(part)
            if not m: return None
            name, number, unit, denom, _ = m.groups()
            amount = Decimal(number) * {'g':Decimal(1000),'mg':Decimal(1),'mcg':Decimal('.001'),'µg':Decimal('.001'),'μg':Decimal('.001'),'ug':Decimal('.001')}[unit]
            if amount <= 0: return None
            # For liquids, retain concentration; offers are not compared per bottle across differing volumes.
            liquid = form in {'oral solution','oral suspension'}
            if liquid != bool(denom): return None
            if denom:
                d = Decimal(denom)
                if d <= 0: return None
                # Retain numerator and denominator to avoid rounding-based false matches.
                strength = [decstr(amount),decstr(d),'mg/ml']
            else: strength = [decstr(amount),'mg/unit']
            items.append([norm(name),strength])
    except (InvalidOperation, KeyError): return None
    if len({i[0] for i in items}) != len(items): return None
    return json.dumps([form,route,release,sorted(items)], separators=(',',':'))

def match(a,b):
    return bool(a and b and a == b)

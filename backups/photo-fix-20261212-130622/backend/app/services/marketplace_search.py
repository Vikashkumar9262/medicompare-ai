"""Public search-index leads only; not pharmacy inventory, checkout or verified offers."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlsplit
import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP
from . import free_search

SELLERS = (
    ('Amazon Pharmacy', 'amazon.in'),
    ('Flipkart', 'flipkart.com'),
    ('Tata 1mg', '1mg.com'),
    ('Netmeds', 'netmeds.com'),
    ('PharmEasy', 'pharmeasy.in'),
    ('Apollo Pharmacy', 'apollopharmacy.in'),
)

def tokens(s):
    s = unicodedata.normalize('NFKC', s).casefold()
    s = re.sub(r'(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)', ' ', s)
    return ' '.join(re.findall(r'[a-z0-9]+', s))

def on_domain(url, domain):
    try:
        u = urlsplit(url)
        h = (u.hostname or '').lower().rstrip('.')
        return u.scheme == 'https' and not u.username and not u.password and (h == domain or h.endswith('.'+domain)) and not u.path.startswith('/go/v1/') and not any(c.isspace() for c in url)
    except (ValueError, TypeError, AttributeError):
        return False

PRICE = re.compile(r'(?:₹|\bINR\s*|\bRs\.?\s*)([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)(?![\d.,])', re.I)

def quote_price(title, snippet, brand, form):
    # Only one explicit amount and one explicit package quantity. Never label as live.
    if not tokens(brand) or (' '+tokens(brand)+' ') not in (' '+tokens(title)+' '):
        return None, None, None
    text = title+' '+snippet
    if re.search(r'\b(?:mrp|save|saving|coupon|cashback|up to|starting|from|off|discount|per month|pack of packs|combo|bundle)\b|%', text, re.I):
        return None, None, None
    values = PRICE.findall(text)
    if len(values) != 1:
        return None, None, None
    p = Decimal(values[0].replace(',',''))
    if not (0 < p <= 1000000): return None, None, None
    # Only tablets/capsules with an explicit number, not ml, vials or doses.
    if form not in ('tablet','capsule'):
        return float(p), None, None
    counts = re.findall(r'\b([1-9]\d{0,3})\s+'+form+r's?\b', text, re.I)
    if len(set(counts)) != 1:
        return float(p), None, None
    n = int(counts[0])
    return float(p), n, float((p/n).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))

def search_sellers(brand, manufacturer, ingredients, form):
    # Send only explicitly confirmed product details, not photo/OCR/PIN.
    checked = datetime.now(timezone.utc).isoformat()
    def one(seller):
        name, domain = seller
        query = f'site:{domain} "{brand.replace(chr(34), "")}" {manufacturer} {" ".join(ingredients)} {form} India price'[:350]
        base = {'seller':name,'domain':domain,'status':'not_checked','listings':[],'stock_status':'unknown'}
        if not free_search.enabled(): return base
        try: hits = free_search.search(query)
        except Exception: return {**base,'status':'search_unavailable'}
        seen = set()
        for hit in hits or []:
            if not isinstance(hit, dict): continue
            url = hit.get('url','')
            if not on_domain(url, domain) or url in seen: continue
            title = str(hit.get('title',''))[:300]; snippet = str(hit.get('snippet',''))[:700]
            # Strong lexical title check: exclude lookalike brand names.
            if (' '+tokens(brand)+' ') not in (' '+tokens(title)+' '): continue
            seen.add(url)
            price, qty, unit = quote_price(title, snippet, brand, form)
            base['listings'].append({'title':title,'snippet':snippet,'url':url,'snippet_price':price,'snippet_pack_units':qty,'snippet_unit_price':unit,'price_kind':'unverified_search_snippet','stock_status':'unknown'})
            if len(base['listings']) == 2: break
        base['status'] = 'listing_leads' if base['listings'] else 'no_usable_listing'
        return base
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(one, SELLERS))
    return {'product':brand,'checked_at':checked,'sellers':rows,'notice':'Search-index listings and quoted prices are unverified and may be stale. Pack, manufacturer, full formulation, stock, delivery PIN and checkout price must be checked with the seller. No automatic substitution or purchase recommendation.'}

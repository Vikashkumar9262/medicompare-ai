"""Read local operator-supplied, authorized availability snapshots. Never infer inventory."""
import json
import re
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from decimal import Decimal, InvalidOperation
from .marketplace_search import tokens
from .catalogue_comparison import key

FEED=Path(__file__).resolve().parents[3]/'data/processed/authorized_availability.json'
LOCATOR='https://janaushadhi.gov.in/locate-kendra'
PORTAL='https://www.janaushadhi.gov.in/'

def valid_url(v):
    try:
        u=urlsplit(v);return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password
    except (ValueError,TypeError,AttributeError):return False

def check_pin(pin):return bool(re.fullmatch(r'[1-9][0-9]{5}',pin))

def amount(v):
    if v is None:return None
    try:
        d=Decimal(str(v));return d if d.is_finite() and 0<=d<=1000000 else None
    except (InvalidOperation,ValueError,TypeError):return None

def read_feed():
    if not FEED.exists(): return None
    try:
        data=json.loads(FEED.read_text(encoding='utf-8-sig'))
        return data if isinstance(data,dict) and isinstance(data.get('offers'),list) and isinstance(data.get('pharmacies'),list) else None
    except (OSError,ValueError):return None

def fresh(value, now):
    try:
        t=datetime.fromisoformat(value.replace('Z','+00:00'))
        return t.tzinfo is not None and timedelta(0)<=now-t<=timedelta(hours=24)
    except (AttributeError,ValueError,TypeError):return False

def availability(pin, brand, manufacturer, ingredients, form):
    if not check_pin(pin):raise ValueError('Enter a six-digit Indian PIN code')
    feed=read_feed(); now=datetime.now(timezone.utc); offers=[]; pharmacies=[]
    target=key(ingredients)
    for row in (feed or {}).get('offers',[]):
        if not isinstance(row,dict):continue
        if row.get('pin')!=pin or not manufacturer.strip() or not target:continue
        if not all(isinstance(row.get(f),str) for f in ('brand','manufacturer','dosage_form','seller','pack')):continue
        if not isinstance(row.get('ingredients'),list) or not all(isinstance(x,str) for x in row['ingredients']):continue
        if tokens(row['brand'])!=tokens(brand) or tokens(row['manufacturer'])!=tokens(manufacturer) or row['dosage_form']!=form or key(row['ingredients'])!=target:continue
        if not fresh(row.get('observed_at'),now) or not valid_url(row.get('source_url')):continue
        if row.get('stock') not in ('in_stock','out_of_stock','unknown') or not row['pack'].strip():continue
        p=amount(row.get('price')); fee=amount(row.get('delivery_fee'))
        eta=row.get('delivery_date')
        try:
            eta=date.fromisoformat(eta).isoformat() if eta and date.fromisoformat(eta)>=now.date() else None
        except (ValueError,TypeError):eta=None
        offers.append({'seller':row['seller'],'pack':row['pack'],'price':float(p) if p is not None else None,'delivery_fee':float(fee) if fee is not None else None,
                       'total':float(p+fee) if p is not None and fee is not None else None,'stock':row['stock'],'delivery_date':eta,'observed_at':row['observed_at'],'source_url':row['source_url']})
    for r in (feed or {}).get('pharmacies',[]):
        if not isinstance(r,dict) or r.get('pin')!=pin or not valid_url(r.get('license_source_url')):continue
        if not all(isinstance(r.get(f),str) and r[f].strip() for f in ('name','address','license_number')):continue
        pharmacies.append({f:r.get(f) for f in ('name','address','license_number','license_source_url','phone')})
    return {'pin':pin,'offers':offers[:50],'pharmacies':pharmacies[:50], 'feed_status':'configured' if feed is not None else 'not_configured',
            'jan_aushadhi':{'locator':LOCATOR,'portal':PORTAL,'stock':'unknown'},
            'notice':'Operator-supplied snapshots, not independently verified live checkout. Same PIN only, not distance ranking. Confirm licence and current stock with pharmacy. No feed means unknown, not out of stock.'}

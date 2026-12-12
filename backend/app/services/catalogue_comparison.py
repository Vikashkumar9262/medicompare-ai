"""Historical catalogue research, not therapeutic equivalence or live offers."""
import re
import unicodedata
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def key(parts):
    out = []
    for item in parts:
        value = unicodedata.normalize('NFKC', item).casefold().strip()
        m = re.fullmatch(r'([^()]+)\s*\(([^()]+)\)', value)
        if not m:
            return ()
        ingredient = ' '.join(m[1].split())
        strength = re.sub(r'\s+', '', m[2])
        if not re.search(r'\d', strength) or not ingredient:
            return ()
        out.append((ingredient, strength))
    return tuple(sorted(out)) if len(set(out)) == len(out) else ()


def form(record):
    name, pack = record.get('name', '').lower(), record.get('pack', '').lower()
    for value in ('tablet', 'capsule', 'injection'):
        if re.search(r'\b'+value+r's?\b', name) and re.search(r'\b'+value+r's?\b', pack):
            return value
    return None


def modified(record):
    return bool(re.search(r'\b(?:mr|sr|xr|er|cr|pr|dr|od|dt|ec|retard|extended|sustained|controlled|dispersible|chewable|enteric|modified)\b', record.get('name',''), re.I))


def pack_units(record, dosage_form):
    pack = record.get('pack','').strip().lower()
    if dosage_form in ('tablet','capsule'):
        m = re.fullmatch(r'(?:strip|bottle|box|blister) of ([1-9]\d*) '+dosage_form+r's?', pack)
    else:
        # Only unambiguous count of injections; never treat ml as a unit count.
        m = re.fullmatch(r'(?:vial|ampoule|box|pack) of ([1-9]\d*) injections?', pack)
    return int(m[1]) if m else None


def unit_price(record, dosage_form):
    n = pack_units(record, dosage_form)
    try:
        p = Decimal(str(record.get('historical_price')))
        return p/n if n and p.is_finite() and p > 0 else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def money(value):
    return float(value.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)) if value is not None else None


def compare(records, parts, dosage_form, release_marked, reference_id=None, brand='', limit=50, manufacturer=''):
    if release_marked:
        raise ValueError('Special release or dosage-form markings need independent formulation verification; catalogue price matching is not supported for them.')
    target = key(parts)
    if not target:
        raise ValueError('Enter each complete active ingredient and strength as Ingredient (100mg).')
    ref = next((r for r in records if str(r['id']) == reference_id), None) if reference_id else None
    if reference_id and (not ref or key(ref.get('composition', [])) != target or form(ref) != dosage_form or modified(ref) != release_marked):
        raise ValueError('Selected catalogue record conflicts with the confirmed label or has uncertain metadata. Clear the reference and compare using the label alone.')
    ref_price = unit_price(ref, dosage_form) if ref else None
    candidates = []
    # Explicit marker agreement is a conservative filter, NOT release verification.
    for r in records:
        if str(r['id']) == reference_id or not r.get('manufacturer','').strip(): continue
        original_manufacturer = ref['manufacturer'] if ref else manufacturer
        if original_manufacturer and r['manufacturer'].strip().casefold() == original_manufacturer.strip().casefold(): continue
        if not ref and brand and re.match(r'^'+re.escape(brand.strip())+r'(?:\b|$)', r['name'], re.I): continue
        if form(r) != dosage_form or modified(r) != release_marked or key(r.get('composition',[])) != target: continue
        p = unit_price(r, dosage_form)
        candidates.append((p, r))
    candidates.sort(key=lambda x:(x[0] is None, x[0] if x[0] is not None else Decimal(0), x[1]['name']))
    rows=[]
    for p,r in candidates[:limit]:
        rows.append({**r, 'pack_units':pack_units(r,dosage_form), 'unit_price':money(p),
                     'unit_difference':money(ref_price-p) if p is not None and ref_price is not None else None,
                     'status':'unverified_catalogue_lead'})
    return {'reference':ref,'reference_unit_price':money(ref_price),'count':len(candidates),'records':rows,
            'price_kind':'historical_catalogue_not_live','notice':'Recorded ingredients and apparent dosage form only. Catalogue may omit ingredients, salt, route, release or other critical details. Price differences are historical arithmetic, not a recommendation or evidence of interchangeability. Verify the complete labels with a pharmacist. Do not switch prescribed medicines using these results.'}

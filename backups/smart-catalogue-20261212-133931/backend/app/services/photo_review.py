"""Conservative photo label hints. Never infer a complete formulation from a catalogue."""
import re
import unicodedata
from machine_learning.real_catalog import retrieve
from backend.app.services.catalogue_comparison import form


def tokens(s):
    s = unicodedata.normalize('NFKC', str(s)).casefold()
    s = re.sub(r'(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)', ' ', s)
    return tuple(re.findall(r'[a-z0-9]+', s))

FORM = re.compile(r'\b(tablet|capsule|injection)s?\b', re.I)
STRENGTH = r'\d+(?:\.\d+)?\s*(?:mg|mcg|g|iu)\b'
# A narrow heuristic for contiguous printed ingredient/form/strength lines.
PRINTED = re.compile(r'^([a-z][a-z ]{2,85}?)\s+(tablet|capsule|injection)s?\s+(?:(?:ip|bp|usp)\s+)?('+STRENGTH+r')$', re.I)
BRAND = re.compile(r'^[a-z][a-z0-9]{2,35}\s*[-–]\s*\d{1,5}(?:\s*(?:mg|mcg))?$', re.I)
NOISE = re.compile(r'\b(?:caution|warning|only|store|batch|expiry|manufactured|marketed|price|keep|dosage|use|children|after|before|contents)\b', re.I)


def review_photo(text, artifact):
    lines = [s.strip() for s in text.splitlines() if s.strip() and len(s.strip())<=120]
    forms = {m[1].lower() for line in lines for m in FORM.finditer(line)}
    dosage = next(iter(forms)) if len(forms)==1 else ''
    parts = []
    # Do not prefill ambiguous multiple ingredient/strength patterns.
    for i in range(len(lines)):
        for n in (1,2,3):
            block = ' '.join(lines[i:i+n])
            if len(lines[i:i+n]) != n or NOISE.search(block): continue
            m = PRINTED.fullmatch(block)
            if m:
                candidate={'name':m[1].strip(),'strength':m[3].strip()}
                if candidate not in parts: parts.append(candidate)
    # A longer matching line may contain a more complete name; only use a unique
    # longest suffix expansion, otherwise ask the user to transcribe.
    if parts:
        longest = max(parts,key=lambda p:len(p['name']))
        parts = [longest] if all(longest['name'].casefold().endswith(p['name'].casefold()) and tokens(longest['strength'])==tokens(p['strength']) for p in parts) else []
    brand_lines = list(dict.fromkeys(s for s in lines if BRAND.fullmatch(s) and not NOISE.search(s)))
    hint = brand_lines[0] if len(brand_lines)==1 else ''
    # Brand-like line first, rather than maximum similarity across all OCR noise.
    # A prefix check intentionally abstains on unknown or misspelled brands.
    if hint:
        q = tokens(hint)
        hits = [r for r in artifact['records'] if tokens(r['name'])[:len(q)]==q and (not dosage or form(r)==dosage)]
    else:
        clean = [s for s in lines if len(s)>=3 and not NOISE.search(s)]
        pool = retrieve('\n'.join(clean), artifact, k=100)
        # Only full product name printed in a single line, or a standalone exact
        # brand token sequence after removing generic dosage-form suffix.
        observed = {tokens(s) for s in clean}
        hits = []
        for r in pool:
            rt = tokens(r['name'])
            core = rt[:-1] if rt and rt[-1] in ('tablet','capsule','injection') else rt
            if (rt in observed or (core and core in observed)) and (not dosage or form(r)==dosage):
                hits.append(r)
    return {'candidates':hits[:5], 'label_hint':{'brand':hint,'parts':parts,'form':dosage},
            'needs_label_review':not bool(hits), 'notice':'Photo text and label hints are unverified. Check the full package including ingredient strengths, salt and strength basis. No substitute is approved.'}

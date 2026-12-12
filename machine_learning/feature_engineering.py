from difflib import SequenceMatcher
from backend.app.services.composition_matcher import signature,norm

def features(a,b):
    keys=('composition','form','route','release')
    sa=signature(*(a.get(k,'') for k in keys)); sb=signature(*(b.get(k,'') for k in keys))
    return [SequenceMatcher(None,norm(a.get('composition')),norm(b.get('composition'))).ratio(),*[int(norm(a.get(k))==norm(b.get(k)) and bool(norm(a.get(k)))) for k in keys[1:]],int(bool(sa and sa==sb))]

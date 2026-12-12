from .composition_matcher import match
NOTICE = 'Catalogue matching is not proof of bioequivalence or therapeutic equivalence. Do not change prescribed medicines without consulting a doctor or pharmacist.'
def eligible(a,b):
    return a.demo == b.demo and a.reviewed and b.reviewed and match(a.signature,b.signature)

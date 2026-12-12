import pytest
from backend.app.services.composition_matcher import signature,match

def sig(c='Paracetamol 650 mg',form='tablet',route='oral',release='immediate'):return signature(c,form,route,release)
@pytest.mark.parametrize('c,form,route,release',[
 ('Paracetamol 500 mg','tablet','oral','immediate'),('Paracetamol 650 mg','tablet','oral','extended'),('Paracetamol 650 mg','capsule','oral','immediate'),('Paracetamol 650 mg + Caffeine 50 mg','tablet','oral','immediate'),('Paracetamol 650 mg','tablet','injection','immediate'),('Paracetamol 650 mg','tablet','oral','unknown'),('Paracetamol 650 mg','tablet','oral',''),('Paracetamol 650 mg extra','tablet','oral','immediate'),('Paracetamol 0 mg','tablet','oral','immediate'),('Paracetamol 650 mg + Paracetamol 650 mg','tablet','oral','immediate'),('Paracetamol 650 mg/5 ml','tablet','oral','immediate')])
def test_reject(c,form,route,release):assert not match(sig(),sig(c,form,route,release))
def test_unit_conversion():assert match(sig(),sig('paracetamol 0.65 g'))
def test_order():assert match(sig('A 20 mg + B 5 mg'),sig('B 5 mg + A 20 mg'))
def test_salt_preserved():assert not match(sig('Drug hydrochloride 10 mg'),sig('Drug 10 mg'))
def test_unknown_never_matches():assert not match(None,None)
def test_liquid():assert not match(sig('Drug 20 mg/5 ml','oral solution'),sig('Drug 20 mg/10 ml','oral solution'))

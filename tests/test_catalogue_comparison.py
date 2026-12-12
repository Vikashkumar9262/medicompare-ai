from backend.app.services.catalogue_comparison import compare
from backend.app.api import photo_search

def row(i, name, company, comp, pack, price):
    return dict(id=str(i),name=name,manufacturer=company,composition=comp,pack=pack,historical_price=price,source='https://example.org')

def rows():
    return [row(1,'Reference Tablet','A',['Example (5mg)'],'strip of 10 tablets',50),row(2,'Other Tablet','B',['Example (5 mg)'],'strip of 15 tablets',45),row(3,'Third Tablet','C',['Example (5mg)'],'strip of 10 tablets',40),row(4,'Other MR Tablet','B',['Example (5mg)'],'strip of 10 tablets',10),row(5,'Other Injection','B',['Example (5mg)'],'vial of 1 Injection',10),row(6,'Other Tablet','B',['Example (50mg)'],'strip of 10 tablets',10),row(7,'Extra Tablet','B',['Example (5mg)','Extra (1mg)'],'strip of 10 tablets',10),row(8,'Same Company Tablet','A',['Example (5mg)'],'strip of 10 tablets',10),row(9,'Unknown Pack Tablet','D',['Example (5mg)'],'box of tablets',10)]

def test_compare_normalized_prices():
    r=compare(rows(),['Example (5mg)'],'tablet',False,'1')
    assert [x['id'] for x in r['records']]==['2','3','9']
    assert r['records'][0]['unit_price']==3 and r['records'][0]['unit_difference']==2
    assert r['records'][-1]['unit_price'] is None
    assert r['price_kind']=='historical_catalogue_not_live'

def test_unknown_brand_and_complete_composition():
    r=compare(rows(),['Example (5mg)','Extra (1mg)','Third (1mg)'],'tablet',False,brand='Absent')
    assert not r['records'] and r['reference_unit_price'] is None

def test_api_label_confirmation(client,monkeypatch):
    monkeypatch.setattr(photo_search,'load',lambda:{'records':rows()})
    body=dict(brand='Absent',ingredients=['Example (5mg)'],dosage_form='tablet',label_confirmed=False)
    assert client.post('/api/photo-search/compare-label',json=body).status_code==422
    body['label_confirmed']=True
    result=client.post('/api/photo-search/compare-label',json=body)
    assert result.status_code==200 and result.json()['reference'] is None

def test_modified_form_blocked():
    import pytest
    with pytest.raises(ValueError):
        compare(rows(),['Example (5mg)'],'tablet',True)

def test_unknown_brand_manufacturer_filter():
    r=compare(rows(),['Example (5mg)'],'tablet',False,brand='Absent',manufacturer='A')
    assert all(x['manufacturer'] != 'A' for x in r['records'])

def test_composition_web_search(client,monkeypatch):
    monkeypatch.setattr(photo_search.free_search,'enabled',lambda:True)
    queries=[]
    def search(q):
        queries.append(q)
        return [{'url':'https://example.org','title':'Research lead'}]
    monkeypatch.setattr(photo_search.free_search,'search',search)
    body=dict(brand='Absent',ingredients=['Example (5mg)'],dosage_form='tablet',label_confirmed=True)
    r=client.post('/api/photo-search/compare-label/web',json=body)
    assert r.status_code==200 and len(queries)==2 and 'Example (5mg)' in queries[1]
    assert len(r.json()['results'])==2

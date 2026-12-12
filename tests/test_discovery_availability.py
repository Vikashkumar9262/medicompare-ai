from datetime import datetime, timezone, timedelta
import json
from backend.app.services import discovery_store as ds, pin_availability as pa
from backend.app.api import photo_search as api

BODY={'brand':'Hydrolink-100','manufacturer':'Example Pharma','ingredients':['Hydrocortisone Sodium Succinate (100mg)'],'dosage_form':'injection','label_confirmed':True}
HIT={'title':'Hydrolink 100 Injection','url':'https://example.org/medicine','snippet':'Example search lead'}

def test_discovery_saved_once_and_searchable(client,monkeypatch,tmp_path):
    monkeypatch.setattr(ds,'DB',tmp_path/'discoveries.sqlite3')
    monkeypatch.setattr(api,'load',lambda:{'records':[]})
    monkeypatch.setattr(api.free_search,'enabled',lambda:True)
    monkeypatch.setattr(api.free_search,'search',lambda q:[HIT])
    first=client.post('/api/photo-search/discover',json=BODY).json()
    second=client.post('/api/photo-search/discover',json=BODY).json()
    assert first['status']=='saved_for_review' and first['record']['status']=='pending_review'
    assert first['record']['id']==second['record']['id']
    rows=client.get('/api/photo-search/discoveries',params={'brand':'Hydrolink 100'}).json()['records']
    assert len(rows)==1 and rows[0]['sources']==[HIT]

def test_lookalike_and_relative_rejected(monkeypatch,tmp_path):
    monkeypatch.setattr(ds,'DB',tmp_path/'discoveries.sqlite3')
    assert ds.save(BODY['brand'],'',BODY['ingredients'],'injection',[{'title':'Hydrolin 100','url':'https://example.org/a'},{'title':'Hydrolink 100','url':'/go/v1/x'}]) is None
    assert ds.find(BODY['brand'])==[]

def test_catalogue_found_does_not_search(client,monkeypatch):
    monkeypatch.setattr(api,'load',lambda:{'records':[{'name':'Hydrolink 100mg Injection'}]})
    monkeypatch.setattr(api.free_search,'search',lambda q:(_ for _ in ()).throw(AssertionError()))
    assert client.post('/api/photo-search/discover',json=BODY).json()['status']=='catalogue_prefix_found'

def test_pin_unknown_without_feed(client,monkeypatch,tmp_path):
    monkeypatch.setattr(pa,'FEED',tmp_path/'none.json')
    r=client.post('/api/photo-search/availability',json={**BODY,'pin':'800001'}).json()
    assert r['feed_status']=='not_configured' and r['offers']==[] and r['jan_aushadhi']['stock']=='unknown'
    assert client.post('/api/photo-search/availability',json={**BODY,'pin':'abc'}).status_code==422

def test_pin_exact_identity_freshness_and_total(monkeypatch,tmp_path):
    path=tmp_path/'feed.json';monkeypatch.setattr(pa,'FEED',path)
    now=datetime.now(timezone.utc)
    offer={**BODY,'pin':'800001','seller':'Example','pack':'vial of 1 injection','price':50,'delivery_fee':10,'stock':'in_stock','observed_at':now.isoformat(),'source_url':'https://example.org/offer'}
    path.write_text(json.dumps({'offers':[offer,{**offer,'pin':'800002'},{**offer,'brand':'Hydrolin-100'},{**offer,'observed_at':(now-timedelta(days=2)).isoformat()},{**offer,'delivery_fee':None}], 'pharmacies':[{'pin':'800001','name':'Example pharmacy','address':'Example address','license_number':'test','license_source_url':'https://example.org/license'}]}))
    r=pa.availability('800001',BODY['brand'],BODY['manufacturer'],BODY['ingredients'],'injection')
    assert len(r['offers'])==2 and r['offers'][0]['total']==60 and r['offers'][1]['total'] is None and len(r['pharmacies'])==1
    assert not pa.availability('800001',BODY['brand'],'',BODY['ingredients'],'injection')['offers']

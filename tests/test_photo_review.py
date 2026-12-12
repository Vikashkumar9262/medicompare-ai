from backend.app.services.photo_review import review_photo

def test_unknown_brand_does_not_force_similar_catalogue_identity():
    a={'records':[{'name':'Hydrolin 100mg Injection','pack':'vial of 1 Injection'}, {'name':'Only 2 Tablet','pack':'strip of 2 tablets'}]}
    r=review_photo('Hydrocortisone\nSodium Succinate\nInjection IP 100 mg\nHydrolink-100\nFor use only',a)
    assert r['candidates']==[] and r['needs_label_review']
    assert r['label_hint']=={'brand':'Hydrolink-100','parts':[{'name':'Hydrocortisone Sodium Succinate','strength':'100 mg'}],'form':'injection'}

def test_exact_brand_and_form_only():
    a={'records':[{'name':'Hydrolink 100mg Injection','pack':'vial of 1 Injection'}, {'name':'Hydrolink 100mg Tablet','pack':'strip of 10 tablets'}, {'name':'Hydrolin 100mg Injection','pack':'vial of 1 Injection'}]}
    r=review_photo('Hydrolink-100\nInjection IP 100 mg',a)
    assert len(r['candidates'])==1 and r['candidates'][0]['name']=='Hydrolink 100mg Injection'

def test_scan_uses_new_reader(client,monkeypatch):
    from backend.app.api import photo_search
    monkeypatch.setattr(photo_search,'load',lambda:{'records':[]})
    monkeypatch.setattr(photo_search,'read_photo',lambda raw:('Hydrolink-100\nHydrocortisone Sodium Succinate Injection IP 100 mg','paddleocr'))
    r=client.post('/api/photo-search/scan',files={'file':('x.jpg',b'fake','image/jpeg')})
    assert r.status_code==200 and r.json()['ocr_engine']=='paddleocr' and r.json()['needs_label_review']

from backend.app.services import marketplace_search as m
from backend.app.api import photo_search


def test_price_only_explicit_and_not_mrp():
    assert m.quote_price('Example 5mg Tablet','10 tablets ₹50','Example 5mg Tablet','tablet') == (50.0,10,5.0)
    assert m.quote_price('Example 5mg Tablet','MRP ₹60 ₹50','Example 5mg Tablet','tablet') == (None,None,None)
    assert m.quote_price('Example 50mg Tablet','10 tablets ₹50','Example 5mg Tablet','tablet') == (None,None,None)
    assert m.quote_price('Example Injection','10 ml ₹50','Example Injection','injection') == (50.0,None,None)


def test_marketplace_domain_validation():
    assert m.on_domain('https://www.amazon.in/item','amazon.in')
    assert not m.on_domain('https://amazon.in.evil.example/item','amazon.in')
    assert not m.on_domain('https://amazon.in@evil.example/item','amazon.in')
    assert not m.on_domain('/go/v1/opaque','amazon.in')


def test_marketplace_api_with_mocked_search(client, monkeypatch):
    monkeypatch.setattr(m.free_search,'enabled',lambda:True)
    def search(q):
        domain=q.split()[0].split(':')[1]
        return [{'url':f'https://{domain}/example','title':'Example 5mg Tablet','snippet':'10 tablets ₹50'},
                {'url':f'https://{domain}.evil.example/example','title':'Example 5mg Tablet','snippet':'₹1'},
                {'url':f'https://{domain}/wrong','title':'Example 50mg Tablet','snippet':'₹1'}]
    monkeypatch.setattr(m.free_search,'search',search)
    body=dict(brand='Example 5mg Tablet',ingredients=['Example (5mg)'],dosage_form='tablet',label_confirmed=True)
    response=client.post('/api/photo-search/marketplaces',json=body)
    assert response.status_code==200
    rows=response.json()['sellers']; assert len(rows)==6
    assert all(len(r['listings'])==1 and r['stock_status']=='unknown' and r['listings'][0]['snippet_unit_price']==5 for r in rows)
    body['label_confirmed']=False
    assert client.post('/api/photo-search/marketplaces',json=body).status_code==422


def test_not_configured(monkeypatch):
    monkeypatch.setattr(m.free_search,'enabled',lambda:False)
    r=m.search_sellers('Example','',['Example (5mg)'],'tablet')
    assert all(s['status']=='not_checked' and not s['listings'] for s in r['sellers'])

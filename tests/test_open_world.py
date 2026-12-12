from backend.app.api import photo_search


def test_missing_brand_does_not_match_lookalike(client, monkeypatch):
    monkeypatch.setattr(photo_search, 'load', lambda: {'records': [{'name': 'Hydrolin 100mg Injection'}]})
    monkeypatch.delenv('BRAVE_SEARCH_API_KEY', raising=False)
    r = client.post('/api/photo-search/web-label', json={'brand': 'Hydrolink-100'})
    assert r.status_code == 200
    assert r.json()['catalogue_prefix_matches'] == 0
    assert r.json()['web_status'] == 'not_configured'
    assert r.json()['results'] == []


def test_label_prefix_normalizes_strength(client, monkeypatch):
    monkeypatch.setattr(photo_search, 'load', lambda: {'records': [{'name': 'Hydrolin 100mg Injection'}]})
    monkeypatch.delenv('BRAVE_SEARCH_API_KEY', raising=False)
    assert client.post('/api/photo-search/web-label', json={'brand': 'Hydrolin-100'}).json()['catalogue_prefix_matches'] == 1
    assert client.post('/api/photo-search/web-label', json={'brand': '   '}).status_code == 422


def test_web_search_without_catalogue_id(client, monkeypatch):
    monkeypatch.setattr(photo_search, 'load', lambda: {'records': []})
    monkeypatch.setenv('BRAVE_SEARCH_API_KEY', 'test-only')
    class Response:
        def raise_for_status(self): pass
        def json(self): return {'web': {'results': [{'url':'https://example.org/label','title':'Example label','description':'Research lead'}, {'url':'javascript:alert(1)'}]}}
    class Client:
        def __init__(self, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def get(self, url, params, headers):
            assert 'Hydrolink' in params['q'] and headers['X-Subscription-Token'] == 'test-only'
            return Response()
    monkeypatch.setattr(photo_search.httpx, 'Client', Client)
    r = client.post('/api/photo-search/web-label', json={'brand':'Hydrolink-100','details':'Injection'})
    assert r.status_code == 200 and r.json()['web_status'] == 'ok'
    assert len(r.json()['results']) == 1 and r.json()['catalogue_prefix_matches'] == 0

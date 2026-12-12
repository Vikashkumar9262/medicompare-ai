import sys
from types import SimpleNamespace
from backend.app.services import free_search
from backend.app.api import photo_search


def test_reject_relative_and_fallback(monkeypatch):
    monkeypatch.setenv('DDGS_BACKENDS','duckduckgo,bing')
    calls=[]
    class Fake:
        def __init__(self, **kwargs): pass
        def text(self, q, **kwargs):
            calls.append(kwargs['backend'])
            if kwargs['backend']=='duckduckgo':
                return [{'href':'/go/v1/opaque'},{'href':'javascript:alert(1)'}]
            return [{'href':'https://example.org/info','title':'Example','body':'Research lead'}, {'href':'https://example.org/info'}]
    monkeypatch.setitem(sys.modules,'ddgs',SimpleNamespace(DDGS=Fake))
    hits=free_search.search('example')
    assert calls==['duckduckgo','bing']
    assert len(hits)==1 and hits[0]['domain']=='example.org'


def test_label_free_without_key(client,monkeypatch):
    monkeypatch.setenv('WEB_SEARCH_PROVIDER','ddgs')
    monkeypatch.delenv('BRAVE_SEARCH_API_KEY',raising=False)
    monkeypatch.setattr(photo_search,'load',lambda:{'records':[]})
    monkeypatch.setattr(free_search,'search',lambda q:[{'url':'https://example.org/info','title':'Example'}])
    response=client.post('/api/photo-search/web-label',json={'brand':'Hydrolink-100'})
    assert response.status_code==200 and response.json()['web_status']=='ok'
    assert response.json()['catalogue_prefix_matches']==0


def test_catalogue_free_without_key(client,monkeypatch):
    monkeypatch.setenv('WEB_SEARCH_PROVIDER','ddgs')
    monkeypatch.delenv('BRAVE_SEARCH_API_KEY',raising=False)
    monkeypatch.setattr(photo_search,'load',lambda:{'records':[{'id':'1','name':'Example','manufacturer':'Example','composition':['Example (5mg)']}], 'fitted_at':'test'})
    monkeypatch.setattr(free_search,'search',lambda q:[])
    assert client.get('/api/photo-search/status').json()['web_enabled'] is True
    response=client.post('/api/photo-search/web/1')
    assert response.status_code==200 and len(response.json()['failed_queries'])==2

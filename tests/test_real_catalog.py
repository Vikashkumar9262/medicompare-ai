from machine_learning.real_catalog import read_catalog,retrieve,evaluate_queries,REQUIRED
from sklearn.feature_extraction.text import TfidfVectorizer
import csv

def test_real_csv_filter(tmp_path):
    p=tmp_path/'fixture.csv';fields=sorted(REQUIRED)
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for i,name,disc in [('1','Example 500 mg','false'),('2','Demo A','false'),('3','Discontinued','true')]:
            w.writerow({'id':i,'name':name,'Is_discontinued':disc,'price(₹)':'19.5','short_composition1':'Example (500mg)'})
    records,skipped=read_catalog(p);assert len(records)==1 and skipped==2 and records[0]['historical_price']==19.5

def test_retrieval_math():
    # Tiny synthetic unit fixture, not a deployed model or training dataset.
    names=['example 500 mg','example 250 mg','other brand'];v=TfidfVectorizer(analyzer='char_wb',ngram_range=(2,4));m=v.fit_transform(names)
    a={'vectorizer':v,'matrix':m,'records':[{'id':str(i),'name':n} for i,n in enumerate(names)]}
    assert retrieve('example 500 mg',a)[0]['id']=='0';assert retrieve('',a)==[]
    assert evaluate_queries(a,[('0','example 500 mg')])['top1']==1

def test_photo_search_requires_real_index(client,monkeypatch):
    from backend.app.api import photo_search
    def missing():raise FileNotFoundError()
    monkeypatch.setattr(photo_search,'load',missing)
    assert client.get('/api/photo-search/status').json()['ready'] is False
    assert client.get('/api/photo-search/retrieve?q=abc').status_code==503
    assert client.post('/api/photo-search/scan',files={'file':('x.txt',b'hi','text/plain')}).status_code==415

def test_composition_leads_not_verified(client,monkeypatch):
    from backend.app.api import photo_search
    a={'records':[{'id':'1','composition':['X (5mg)']},{'id':'2','composition':['X (5mg)']},{'id':'3','composition':['X (10mg)']}]}
    monkeypatch.setattr(photo_search,'load',lambda:a)
    result=client.get('/api/photo-search/composition/1').json()
    assert result['status']=='unverified_research_leads' and [r['id'] for r in result['records']]==['2']
    monkeypatch.delenv('BRAVE_SEARCH_API_KEY',raising=False)
    assert client.post('/api/photo-search/web/1').status_code==503

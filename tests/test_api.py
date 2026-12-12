from io import BytesIO
from PIL import Image

def find(c,name):return next(x for x in c.get('/api/medicines').json() if x['brand']==name)
def test_health(client):assert client.get('/health').json()['status']=='ok'
def test_demo_search(client):assert len(client.get('/api/medicines?q=Paracetamol').json())==9
def test_real_isolation(client):assert client.get('/api/medicines?demo=false').json()==[]
def test_compare(client):
    ref=find(client,'Demo Para A');r=client.get(f"/api/alternatives/{ref['id']}?units=30").json(); assert {x['brand'] for x in r['candidates']}=={'Demo Para B','Demo Para C','Demo Generic P'};assert len(r['reference']['offers'])==2
    c=next(x for x in r['candidates'] if x['brand']=='Demo Para C')['offers'][0];assert c['unit_price']==1.9 and c['estimated_total']==57 and c['estimated_savings']==39
    assert 'not proof' in r['notice']
def test_unknown(client):
    ref=find(client,'Demo Unknown');r=client.get(f"/api/alternatives/{ref['id']}").json();assert r['candidates']==[] and r['status']=='manual_review_required'
def test_ceil(client):
    ref=find(client,'Demo Para C');r=client.get(f"/api/alternatives/{ref['id']}?units=16").json();assert r['reference']['offers'][0]['estimated_total']==57

def test_bad_units(client):assert client.get('/api/alternatives/1?units=0').status_code==422
def test_404(client):assert client.get('/api/medicines/99999').status_code==404
def test_analytics(client):assert client.get('/api/analytics').json()['medicines']==9
def test_history(client):assert len(client.get(f"/api/prices/{find(client,'Demo Para A')['id']}").json())==2
def test_assistant(client):assert client.get('/api/assistant/1').json()['demo']
def test_ocr_validation(client):assert client.post('/api/scanner',files={'file':('x.txt',b'hello','text/plain')}).status_code==415
def test_ocr_bad_image(client):assert client.post('/api/scanner',files={'file':('x.png',b'not an image','image/png')}).status_code==422

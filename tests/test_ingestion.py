import csv,pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
from backend.app.database import Base,Medicine,Offer
from pipelines.ingest_medicines import ingest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
@pytest.fixture
def db():
    e=create_engine('sqlite://');Base.metadata.create_all(e)
    with Session(e) as s:yield s

def test_idempotent(db):
    for _ in range(2):assert ingest(ROOT/'data/demo_catalog.csv',db,allow_demo=True)==10
    assert len(db.scalars(select(Medicine)).all())==9 and len(db.scalars(select(Offer)).all())==10

def test_demo_opt_in(db):
    with pytest.raises(ValueError):ingest(ROOT/'data/demo_catalog.csv',db)

def real_csv(tmp_path,price='20'):
    f=tmp_path/'real.csv'; rows=list(csv.DictReader(open(ROOT/'data/demo_catalog.csv')));r=rows[0];r.update(external_id='R1',demo='false',source='Example fixture',source_url='https://example.com',kind='historical',price=price);w=csv.DictWriter(f.open('w',newline=''),fieldnames=r.keys());w.writeheader();w.writerow(r);return f

def test_review_gate(db,tmp_path):
    f=real_csv(tmp_path);ingest(f,db);assert not db.scalar(select(Medicine)).reviewed;ingest(f,db,curated=True);assert db.scalar(select(Medicine)).reviewed

def test_invalid_price_rolls_back(db,tmp_path):
    with pytest.raises(ValueError):ingest(real_csv(tmp_path,'-1'),db)
    assert db.scalar(select(Medicine)) is None

def test_changed_formulation_rejected(db,tmp_path):
    f=real_csv(tmp_path);ingest(f,db,curated=True)
    rows=list(csv.DictReader(f.open()));rows[0]['composition']='Paracetamol 500 mg'
    with f.open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    with pytest.raises(ValueError):ingest(f,db,curated=True)
    assert db.scalar(select(Medicine)).composition=='Paracetamol 650 mg'

"""Optional Celery worker for explicitly authorized local CSV feeds."""
from celery import Celery
from backend.app.config import REDIS_URL,ROOT
from backend.app.database import SessionLocal,init_db
from pipelines.ingest_medicines import ingest
app=Celery('medicompare',broker=REDIS_URL,backend=REDIS_URL)
@app.task
def import_authorized_feed(filename):
    root=(ROOT/'data/raw').resolve(); path=(root/filename).resolve()
    if root not in path.parents or path.suffix.lower()!='.csv':raise ValueError('Only CSV files under data/raw')
    init_db()
    with SessionLocal() as db:return ingest(path,db)

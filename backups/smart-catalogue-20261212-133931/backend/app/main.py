from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from .config import ROOT,DEMO_SEED
from .database import init_db,SessionLocal,Medicine
from .api import medicines,alternatives,prices,scanner,analytics,assistant,photo_search
from pipelines.ingest_medicines import ingest
@asynccontextmanager
async def lifespan(app):
    init_db()
    if DEMO_SEED:
        with SessionLocal() as db:
            if db.scalar(select(Medicine.id).where(Medicine.demo==True).limit(1)) is None: ingest(ROOT/'data/demo_catalog.csv',db,allow_demo=True)
    yield
app=FastAPI(title='MediCompare AI',version='2.0.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_methods=['GET','POST'],allow_headers=['*'])
for module in [medicines,alternatives,prices,scanner,analytics,assistant,photo_search]: app.include_router(module.router)
@app.get('/health')
def health(): return {'status':'ok','version':'2.0.0'}

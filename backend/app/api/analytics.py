from fastapi import APIRouter,Depends
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from ..database import get_db,Medicine,Offer
router=APIRouter(prefix='/api/analytics',tags=['analytics'])
@router.get('')
def analytics(demo:bool=True,db:Session=Depends(get_db)):
    base=Medicine.demo==demo
    return {'medicines':db.scalar(select(func.count()).select_from(Medicine).where(base)), 'reviewed':db.scalar(select(func.count()).select_from(Medicine).where(base,Medicine.reviewed==True)), 'generic':db.scalar(select(func.count()).select_from(Medicine).where(base,Medicine.generic==True)), 'offer_observations':db.scalar(select(func.count()).select_from(Offer).join(Medicine).where(base)), 'formulation_groups':db.scalar(select(func.count(func.distinct(Medicine.signature))).where(base,Medicine.reviewed==True))}

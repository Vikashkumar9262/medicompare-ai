from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from ..database import Medicine,get_db
from ..services.safety_validator import NOTICE
router=APIRouter(prefix='/api/assistant',tags=['source-grounded catalogue explanation'])
@router.get('/{medicine_id}')
def explain(medicine_id:int,db:Session=Depends(get_db)):
    m=db.get(Medicine,medicine_id)
    if not m: raise HTTPException(404,'Medicine not found')
    return {'answer':f'{m.brand}: catalogue lists {m.composition}; form {m.form}; route {m.route}; release {m.release}. '+('Formulation metadata marked reviewed.' if m.reviewed else 'Metadata requires review.'),'source':m.source,'source_url':m.source_url,'demo':m.demo,'notice':NOTICE,'mode':'deterministic retrieval, not medical advice'}

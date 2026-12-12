from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from ..database import get_db,Medicine
from ..services.price_comparator import offer_dict
router=APIRouter(prefix='/api/prices',tags=['price history'])
@router.get('/{medicine_id}')
def history(medicine_id:int,db:Session=Depends(get_db)):
    m=db.get(Medicine,medicine_id)
    if not m: raise HTTPException(404,'Medicine not found')
    return [offer_dict(o,compare=m.form in {'tablet','capsule'}) for o in sorted(m.offers,key=lambda x:x.observed_at)]

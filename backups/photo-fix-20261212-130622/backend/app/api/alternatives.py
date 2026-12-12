from fastapi import APIRouter,Depends,Query,HTTPException
from sqlalchemy.orm import Session
from ..database import get_db,Medicine
from ..services.recommendation import comparison
router=APIRouter(prefix='/api/alternatives',tags=['comparison'])
@router.get('/{medicine_id}')
def alternatives(medicine_id:int,units:int=Query(10,ge=1,le=10000),db:Session=Depends(get_db)):
    m=db.get(Medicine,medicine_id)
    if not m: raise HTTPException(404,'Medicine not found')
    return comparison(db,m,units)

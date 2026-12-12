from fastapi import APIRouter,Depends,Query,HTTPException
from sqlalchemy import select,or_,func
from sqlalchemy.orm import Session
from ..database import get_db,Medicine
from ..services.recommendation import serialize
router=APIRouter(prefix='/api/medicines',tags=['catalogue'])
@router.get('')
def search(q:str=Query('',max_length=150),demo:bool=True,limit:int=Query(30,ge=1,le=100),db:Session=Depends(get_db)):
    stmt=select(Medicine).where(Medicine.demo==demo)
    if q.strip():
        term=q.strip(); stmt=stmt.where(or_(Medicine.brand.icontains(term,autoescape=True),Medicine.composition.icontains(term,autoescape=True)))
    rows=db.scalars(stmt.order_by(Medicine.brand,Medicine.id).limit(limit)).all()
    return [serialize(m) for m in rows]
@router.get('/{medicine_id}')
def detail(medicine_id:int,db:Session=Depends(get_db)):
    m=db.get(Medicine,medicine_id)
    if not m: raise HTTPException(404,'Medicine not found')
    return serialize(m)

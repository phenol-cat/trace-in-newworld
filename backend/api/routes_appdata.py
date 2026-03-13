from fastapi import APIRouter , Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from database.connection import get_db
from database.models import APP_Data,ActivityLog

router = APIRouter(prefix="/api/appdata",tags=["AppData"])

#前端发来的数据格式
class AppDataUpdate(BaseModel):
    app_name:str
    display_name:str
    category:str

@router.get("/all")
def get_all_appdata(db:Session=Depends(get_db)):
    records=db.query(APP_Data).all()
    return[
        {
        "app_name":r.app_name,
        "category_name":r.category_name,
        "display_name":r.display_name
    }
    for r in records
    ]

@router.put("/update")
def update_appdata(req:AppDataUpdate,db:Session=Depends(get_db)):
    record=db.query(APP_Data).filter(APP_Data.app_name==req.app_name).first()
    if record:
        record.category_name=req.category
        record.display_name=req.display_name

    else:
        record=APP_Data(
            app_name=req.app_name,
            category_name=req.category,
            display_name=req.dispaly_name
        )
        db.add(record)
    db.query(ActivityLog).filter(ActivityLog.app_name==req.app_name).update(
        {"category":req.category}
    )
    db.commit()
    return {"message":"successfully update appdata"}
# backend/api/routes_focus.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from datetime import datetime

from database.connection import get_db
from database.models import FocusSession, ActivityLog

router = APIRouter(prefix="/api/focus", tags=["Focus"])

# ==========================================
# 1. 定义前端发来的数据格式 (Pydantic 模型)
# ==========================================
class FocusStartRequest(BaseModel):
    task_name: str
    planned_duration: int        # 计划专注的秒数 (如 25*60 = 1500)
    target_apps: List[str]       # 前端传来的白名单数组: ["Code.exe", "chrome.exe"]

class FocusEndRequest(BaseModel):
    session_id: int              # 结束哪个任务
    is_completed: bool           # 是正常完成(True)还是中途放弃(False)?

# ==========================================
# 2. 接口：开始专注
# ==========================================
@router.post("/start")
def start_focus(req: FocusStartRequest, db: Session = Depends(get_db)):
    """前端点击【开始专注】时调用"""
    # 将数组 ["A.exe", "B.exe"] 变成字符串 "A.exe,B.exe" 存入数据库
    target_apps_str = ",".join(req.target_apps)
    
    new_session = FocusSession(
        task_name=req.task_name,
        planned_duration=req.planned_duration,
        target_apps=target_apps_str,
        start_time=datetime.now()
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session) # 刷新以获取数据库分配的 id
    
    return {
        "session_id": new_session.id, 
        "message": "专注已开始，后台正在统计纯度..."
    }

# ==========================================
# 3. 接口：结束专注并计算得分 (核心逻辑)
# ==========================================
@router.post("/end")
def end_focus(req: FocusEndRequest, db: Session = Depends(get_db)):
    """前端点击【放弃】或倒计时结束时调用"""
    # 1. 找到这根番茄钟记录
    session = db.query(FocusSession).filter(FocusSession.id == req.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="找不到该专注记录")

    # 2. 记录结束时间，算出到底坚持了多少秒
    session.end_time = datetime.now()
    session.is_completed = req.is_completed
    session.actual_duration = int((session.end_time - session.start_time).total_seconds())

    # 3. 核心算法：计算专注纯度
    focused_time = 0
    percentage = 0.0
    
    if session.target_apps and session.actual_duration > 0:
        target_apps_list = session.target_apps.split(",")
        
        # 去 ActivityLog (流水账) 里查：
        # 条件1: 记录时间在这段专注时间内
        # 条件2: 软件名在白名单里
        valid_logs = db.query(ActivityLog).filter(
            ActivityLog.start_time >= session.start_time,
            ActivityLog.start_time <= session.end_time,
            ActivityLog.app_name.in_(target_apps_list)
        ).all()
        
        # 把这些有效时间加起来
        focused_time = sum(log.duration for log in valid_logs)
        
        # 计算百分比 (保留两位小数)
        percentage = round((focused_time / session.actual_duration) * 100, 2)
        # 防止误差导致超过 100%
        percentage = min(percentage, 100.0)

    # 4. 把成绩写进数据库
    session.focus_percentage = percentage
    db.commit()

    return {
        "session_id": session.id,
        "actual_duration_seconds": session.actual_duration,
        "focused_time_seconds": focused_time,
        "focus_percentage": percentage,
        "message": f"专注结束！您的专注纯度为 {percentage}%"
}
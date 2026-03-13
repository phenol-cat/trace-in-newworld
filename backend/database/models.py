# backend/database/models.py
from sqlalchemy import Column, Integer, String, DateTime, Boolean,Float
from database.connection import Base
from datetime import datetime

# ==========================================
# 仓库 1：记录软件使用时间的“流水账”
# ==========================================
class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    app_name = Column(String, index=True)               
    window_title = Column(String)                       
    category = Column(String, default="未分类")         # 会根据仓库 3 自动填写
    start_time = Column(DateTime, default=datetime.now) 
    end_time = Column(DateTime, default=datetime.now)   
    duration = Column(Integer, default=0)               

# ==========================================
# 仓库 2：记录番茄钟专注模式的“打卡记录”
# ==========================================
class FocusSession(Base):
    __tablename__ = "focus_sessions"

    id = Column(Integer, primary_key=True, index=True)
    task_name = Column(String)                          
    start_time = Column(DateTime, default=datetime.now) 
    end_time = Column(DateTime, nullable=True)          
    planned_duration = Column(Integer)                  
    actual_duration = Column(Integer, default=0)        
    is_completed = Column(Boolean, default=False)       
    target_apps=Column(String)
    focus_percentage=Column(Float, default=0.0)

# ==========================================
# 仓库 3：APP数据
# ==========================================
class APP_Data(Base):
    __tablename__ = "app_categories"

    id = Column(Integer, primary_key=True, index=True)
    app_name = Column(String, unique=True, index=True)  
    category_name = Column(String, default="未分类")    
    display_name = Column(String, nullable=True)
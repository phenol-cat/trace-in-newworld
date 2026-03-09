# backend/api/routes_stats.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta, date
from database.connection import get_db
from database.models import ActivityLog

# 创建一个 API 路由组，统一加上 /api/stats 前缀
router = APIRouter(prefix="/api/stats", tags=["Stats"])

def get_aggregated_stats(db: Session, start_date: datetime, end_date: datetime):
    """
    通用查询函数：根据时间范围聚合应用使用时长
    """
    # 核心 SQL: SELECT app_name, category, SUM(duration) ... GROUP BY app_name
    results = (
        db.query(
            ActivityLog.app_name,
            ActivityLog.category,
            func.sum(ActivityLog.duration).label("total_seconds")
        )
        .filter(ActivityLog.start_time >= start_date)
        .filter(ActivityLog.start_time < end_date)
        .group_by(ActivityLog.app_name, ActivityLog.category)
        # 直接在数据库层面按使用时长降序排列
        .order_by(func.sum(ActivityLog.duration).desc())
        .all()
    )
    
    # 将查询结果转换为前端需要的 JSON 数组列表
    return [
        
        {
            "app_name": row.app_name,
            "category": row.category,
            "total_seconds": int(row.total_seconds) if row.total_seconds else 0
        }
        for row in results
    ]

@router.get("/today")
def get_today_stats(db: Session = Depends(get_db)):
    """获取今日数据统计"""
    today = date.today()
    # 今天的 00:00:00
    start_of_day = datetime.combine(today, datetime.min.time())
    # 明天的 00:00:00 (作为结束边界)
    end_of_day = start_of_day + timedelta(days=1)
    
    return get_aggregated_stats(db, start_of_day, end_of_day)

@router.get("/week")
def get_week_stats(db: Session = Depends(get_db)):
    """获取本周数据统计 (以周一为起点)"""
    today = date.today()
    # 算出今天是周几 (0是周一，6是周日)
    weekday = today.weekday()
    # 算出本周一的日期
    start_of_week_date = today - timedelta(days=weekday)
    
    start_of_week = datetime.combine(start_of_week_date, datetime.min.time())
    # 下周一的 00:00:00
    end_of_week = start_of_week + timedelta(days=7)
    
    return get_aggregated_stats(db, start_of_week, end_of_week)

@router.get("/month")
def get_month_stats(db: Session = Depends(get_db)):
    """获取本月数据统计"""
    today = date.today()
    # 本月 1 号的 00:00:00
    start_of_month = datetime.combine(today.replace(day=1), datetime.min.time())
    
    # 算下个月 1 号 (处理 12 月跨年的情况)
    if today.month == 12:
        next_month_date = today.replace(year=today.year + 1, month=1, day=1)
    else:
        next_month_date = today.replace(month=today.month + 1, day=1)
        
    end_of_month = datetime.combine(next_month_date, datetime.min.time())
    
    return get_aggregated_stats(db, start_of_month, end_of_month)

@router.get("/hourly_distribution")
def get_hourly_distribution(db: Session = Depends(get_db)):
    """获取今日 24 小时的堆叠分布数据（处理跨小时截断）"""
    today = date.today()
    start_of_day = datetime.combine(today, datetime.min.time())
    end_of_day = start_of_day + timedelta(days=1)

    # 1. 查出今天所有的活动记录
    logs = db.query(ActivityLog).filter(
        ActivityLog.end_time > start_of_day,
        ActivityLog.start_time < end_of_day
    ).all()

    # 2. 准备 24 个“桶”，代表 00 到 23 时
    # 结构: { 0: {"Chrome.exe": 1500, "Code.exe": 2100}, 1: {...}, ... }
    buckets = {i: {} for i in range(24)}

    # 3. 核心算法：时间段切割
    for log in logs:
        app = log.app_name or "未知"
        # 限制时间范围在今天以内
        curr_start = max(log.start_time, start_of_day)
        curr_end = min(log.end_time, end_of_day)

        # 如果这个记录跨越了多个小时，循环切割它
        while curr_start < curr_end:
            hour = curr_start.hour
            # 算出当前这个小时的最后一秒（比如 13:59:59 的下一刻 14:00:00）
            next_hour_start = (curr_start.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1))
            
            # 这段被切下来的时间的结束点：要么是记录真正结束的时间，要么是这个小时结束的时间
            segment_end = min(curr_end, next_hour_start)
            segment_duration = (segment_end - curr_start).total_seconds()
            
            # 把切下来的秒数扔进对应的桶里
            if app not in buckets[hour]:
                buckets[hour][app] = 0
            buckets[hour][app] += segment_duration
            
            # 游标移到下一段
            curr_start = segment_end

    # 4. 把数据转成前端 ECharts 最喜欢的格式 (直接转成分钟)
    result = []
    for hour in range(24):
        row = {"hour": f"{hour:02d}:00"}
        for app_name, seconds in buckets[hour].items():
            row[app_name] = round(seconds / 60, 2) # 转为分钟
        result.append(row)

    return result
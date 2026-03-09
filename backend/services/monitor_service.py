# backend/services/monitor_service.py
import time
import sys
from datetime import datetime
import pygetwindow as gw
import psutil

# 仅在 Windows 系统下导入底层接口，用于通过窗口句柄定位进程
if sys.platform == "win32":
    import win32process

from database.connection import SessionLocal
from database.models import ActivityLog, AppCategory

def get_active_app_info():
    """
    获取当前活动窗口的标题及对应的进程名称。
    
    Returns:
        tuple: (app_name: str, window_title: str)。若无法获取则返回 (None, None)。
    """
    try:
        # 获取当前处于焦点状态的窗口句柄
        window = gw.getActiveWindow()
        if not window or window._hWnd == 0:
            return None, None
        
        # Windows 环境下：通过底层 API 将窗口句柄转换为进程 ID，继而获取执行文件名
        if sys.platform == "win32":
            _, pid = win32process.GetWindowThreadProcessId(window._hWnd)
            process = psutil.Process(pid)
            app_name = process.name()
        else:
            # 预留跨平台支持接口
            app_name = "unknown_os_app"
            
        return app_name, window.title
    except Exception:
        # 忽略无法捕获信息的系统级弹窗、权限拦截或进程已退出的异常情况
        return None, None

def get_or_create_category(db, app_name):
    """
    查询指定应用程序对应的分类标签。
    若数据库中无相关记录，则自动初始化该应用映射，并赋默认值“未分类”。
    
    Args:
        db: 数据库会话实例 (SQLAlchemy Session)
        app_name (str): 应用程序名称 (如 .exe 文件名)
        
    Returns:
        str: 应用程序所属分类
    """
    if not app_name:
        return "未知"
        
    # 查询 AppCategory 表中是否存在该映射记录
    category_record = db.query(AppCategory).filter(AppCategory.app_name == app_name).first()
    
    # 若为首次记录，执行初始化写入
    if not category_record:
        new_category = AppCategory(app_name=app_name, category_name="未分类")
        db.add(new_category)
        db.commit()
        return "未分类"
        
    # 若记录已存在，返回持久化的分类信息 (包含可能已被前端更新的值)
    return category_record.category_name

def start_monitoring():
    """
    启动并挂起系统活动监控服务进程。
    
    采用“区间合并”策略：持续轮询当前活动窗口，仅在窗口焦点切换或标题发生变更时，
    才计算上一时间段的驻留持续时间，并执行数据库写入操作，以最小化磁盘 I/O 消耗。
    """
    db = SessionLocal()
    print("启动系统活动监控服务...")
    
    # 初始化状态变量
    current_app = None
    current_title = None
    current_category = "未分类"
    start_time = datetime.now()

    try:
        while True:
            # 设置轮询间隔为 1 秒，平衡监控精度与 CPU 资源消耗
            time.sleep(1)
            
            new_app, new_title = get_active_app_info()

            # 触发状态机转换：检测到焦点应用变更，或同一应用内的子窗口标题变更
            if new_app != current_app or new_title != current_title:
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()

                # 记录有效区间：仅写入驻留时间大于等于 1 秒的记录，过滤掉极快速的切屏操作
                if current_app and duration >= 1:
                    log_entry = ActivityLog(
                        app_name=current_app,
                        window_title=current_title,
                        category=current_category,
                        start_time=start_time,
                        end_time=end_time,
                        duration=int(duration)
                    )
                    db.add(log_entry)
                    db.commit()
                    print(f"[{current_category}] {current_app} | 驻留时长: {int(duration)}s")

                # 若应用发生实质性切换，重新查询新应用的分类字典
                if new_app != current_app:
                    current_category = get_or_create_category(db, new_app)

                # 刷新状态基准，开启下一生命周期的计时
                current_app = new_app
                current_title = new_title
                start_time = datetime.now()
                
    except KeyboardInterrupt:
        # 捕获 Ctrl+C 终端中断信号，执行退出
        print("\n监控服务已安全挂起并退出。")
    finally:
        # 确保生命周期结束时正确释放数据库连接池资源
        db.close()
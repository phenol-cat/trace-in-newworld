# backend/main.py
import threading
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# 导入各个模块
from database.connection import engine, Base
from services.monitor_service import start_monitoring
from api import routes_stats , routes_focus,routes_appdata

# 1. 启动时的生命周期管理（在这里启动后台监控线程）
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 确保数据库表结构都已创建
    Base.metadata.create_all(bind=engine)
    print("数据库初始化完成")

    # 启动后台监控线程 (daemon=True 表示主程序退出时，这个线程也会自动结束)
    monitor_thread = threading.Thread(target=start_monitoring, daemon=True)
    monitor_thread.start()
    print("后台监控线程已启动")
    
    yield  # 这里是 FastAPI 运行的时间段
    
    print("正在关闭服务器...")

# 2. 初始化 FastAPI 应用
app = FastAPI(
    title="Trace In Newworld API",
    description="PC 使用时长统计与番茄钟后台服务",
    version="0.1.0",
    lifespan=lifespan
)

# 3. 配置跨域访问 (CORS)
# 允许前端 (如 http://localhost:5173) 访问后端接口，防止被浏览器拦截
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境中建议修改为实际的 Vue 地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. 注册 API 路由
# 把出货口（路由）接到主干道上
app.include_router(routes_stats.router)
app.include_router(routes_focus.router)
app.include_router(routes_appdata.router)
# 5. 根目录测试接口
@app.get("/")
def read_root():
    return {"status": "running", "message": "Trace In Newworld 后端已启动"}

# 仅在直接运行此脚本时启动 Uvicorn 服务器
if __name__ == "__main__":
    # 启动命令：运行在本地 8000 端口
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
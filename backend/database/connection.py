from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from core.config import DATABASE_URL

# 创建数据库引擎
# check_same_thread=False 是 SQLite 独有的要求，因为我们的 FastAPI 接口和后台监控会同时读写数据库
engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False}
)

# 创建一个数据库会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建一个模型基类，以后所有的数据库表都要继承它
Base = declarative_base()

# 这是一个依赖函数，FastAPI 以后会用到它来获取数据库连接
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
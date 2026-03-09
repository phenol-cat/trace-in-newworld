import os
from platformdirs import user_data_dir

# 软件的基础信息（用于生成 AppData 下的文件夹名）
APP_NAME = "TimeTrackerPro"
APP_AUTHOR = "TimeTrackerDev" 

# 获取当前系统下合法的用户数据目录 (Windows下通常是 C:\Users\xxx\AppData\Local\TimeTrackerDev\TimeTrackerPro)
DATA_DIR = user_data_dir(appname=APP_NAME, appauthor=APP_AUTHOR)

# 确保这个文件夹存在，如果不存在就自动创建
os.makedirs(DATA_DIR, exist_ok=True)

# 拼接出 SQLite 数据库的完整绝对路径
DB_PATH = os.path.join(DATA_DIR, "timetracker.db")

# SQLAlchemy 需要的数据库连接 URL 格式
DATABASE_URL = f"sqlite:///{DB_PATH}"

# 其他全局配置可以以后加在这里，比如：
# DEFAULT_POMODORO_MINUTES = 25
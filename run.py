# run_dev.py
import subprocess
import os
import sys
import time

def main():
    # 获取当前脚本所在的项目根目录
    root_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.join(root_dir, 'backend')
    frontend_dir = os.path.join(root_dir, 'frontend')

    # 1. 自动寻找 Windows 下的 Python 虚拟环境
    venv_python = os.path.join(root_dir, '.venv', 'Scripts', 'python.exe')
    
    if not os.path.exists(venv_python):
        print("❌ 找不到后端的虚拟环境！请确保你已经创建了venv")
        return

    print("🚀 [1/2] 正在启动 Python 后端服务...")
    # 启动后端 (直接使用 venv 里的 python 执行 main.py，免去手动 activate)
    backend_process = subprocess.Popen(
        [venv_python, 'main.py'], 
        cwd=backend_dir
    )

    # 稍微等 2 秒，让后端的 FastAPI 和 监控线程先跑起来
    time.sleep(2)

    print("🎨 [2/2] 正在启动 Electron 前端界面...")
    # 启动前端 (Windows 下由于 npm 是个批处理指令，需要用 npm.cmd)
    npm_cmd = 'npm.cmd' if sys.platform == 'win32' else 'npm'
    frontend_process = subprocess.Popen(
        [npm_cmd, 'run', 'dev'], 
        cwd=frontend_dir
    )

    try:
        # 让脚本保持运行，等待两个进程结束
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        # 当你在终端按下 Ctrl+C 时，同时干掉前后端
        print("\n🛑 收到停止信号，正在安全关闭所有服务...")
        frontend_process.terminate()
        backend_process.terminate()
        print("✅ 已成功退出 Trace-In-Newworld 开发环境")

if __name__ == '__main__':
    main()
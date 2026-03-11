"""
DDAgent 快速启动脚本

用法:
    python quickstart.py install     # 安装依赖
    python quickstart.py check       # 检查环境
    python quickstart.py run         # 运行 CLI
    python quickstart.py serve       # 启动 API 服务
"""

import sys
import subprocess
from pathlib import Path


def print_header(text: str):
    """打印标题"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")


def install_dependencies():
    """安装依赖"""
    print_header("安装 DDAgent 依赖")

    # 安装主依赖
    print("正在安装主依赖...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-e", "."])

    # 安装 Playwright 浏览器
    print("正在安装 Playwright 浏览器...")
    subprocess.check_call([sys.executable, "-m", "playwright", "install"])

    print("\n安装完成！")
    print("\n下一步:")
    print("1. 确保 Ollama 已安装并运行：https://ollama.ai")
    print("2. 拉取模型：ollama pull qwen2.5:7b")
    print("3. 运行 ddagent --help 查看帮助")


def check_environment():
    """检查环境"""
    print_header("检查 DDAgent 环境")

    # 检查 Python 版本
    print(f"Python 版本：{sys.version}")
    assert sys.version_info >= (3, 11), "需要 Python 3.11+"

    # 检查关键依赖
    try:
        import langgraph
        print(f"✓ LangGraph: {langgraph.__version__}")
    except ImportError:
        print("✗ LangGraph: 未安装")

    try:
        import fastapi
        print(f"✓ FastAPI: {fastapi.__version__}")
    except ImportError:
        print("✗ FastAPI: 未安装")

    try:
        import ollama
        print(f"✓ Ollama: {ollama.__version__ if hasattr(ollama, '__version__') else 'installed'}")
    except ImportError:
        print("✗ Ollama: 未安装")

    try:
        import playwright
        print(f"✓ Playwright: {playwright.__version__}")
    except ImportError:
        print("✗ Playwright: 未安装")

    # 检查 Ollama 服务
    print("\n检查 Ollama 服务...")
    try:
        import ollama
        models = ollama.list()
        print(f"✓ Ollama 服务可用，本地模型：{len(models.get('models', []))} 个")
    except Exception as e:
        print(f"✗ Ollama 服务不可用：{e}")
        print("  请确保 Ollama 已安装并运行")
        print("  访问 https://ollama.ai 下载安装")

    print("\n环境检查完成！")


def run_cli():
    """运行 CLI"""
    from interfaces.cli.main import app
    app()


def run_server():
    """运行 API 服务"""
    print_header("启动 DDAgent API 服务")
    from interfaces.api.main import run_server
    run_server()


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print(__doc__)
        return

    command = sys.argv[1]

    if command == "install":
        install_dependencies()
    elif command == "check":
        check_environment()
    elif command == "run":
        run_cli()
    elif command == "serve":
        run_server()
    else:
        print(f"未知命令：{command}")
        print(__doc__)


if __name__ == "__main__":
    main()

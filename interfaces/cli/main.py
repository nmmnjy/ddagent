"""DDAgent CLI 主入口"""

import typer
import sys
from typing import Optional
from loguru import logger

from config.settings import settings
from config.exceptions import DDAgentException
from core.agent import get_agent, reset_agent
from tools import register_all_tools


# 初始化 Typer 应用
app = typer.Typer(
    name="ddagent",
    help="DDAgent - 个人智能体 CLI",
    add_completion=True
)

# 配置日志
logger.remove()
logger.add(
    sys.stderr,
    level=settings.log_level,
    format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
)


@app.command("chat")
def chat(
    message: str = typer.Argument(..., help="要发送的消息"),
    session: Optional[str] = typer.Option(None, "--session", "-s", help="会话 ID"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="显示详细信息")
):
    """
    与 Agent 进行对话

    示例:
        ddagent chat "帮我分析当前目录的文件"
        ddagent chat "今天天气如何" -s my-session
    """
    try:
        agent = get_agent()
        response = agent.run(message, session_id=session)

        if verbose:
            typer.echo(f"\n{'='*50}")
            typer.echo(f"Session: {session or 'new'}")
            typer.echo(f"{'='*50}\n")

        typer.echo(f"\nAssistant: {response}\n")

    except DDAgentException as e:
        typer.echo(f"错误：{e}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(f"未知错误：{e}", err=True)
        raise typer.Exit(code=1)


@app.command("interactive")
def interactive(
    session: Optional[str] = typer.Option(None, "--session", "-s", help="会话 ID")
):
    """
    进入交互式对话模式

    输入 'quit' 或 'exit' 退出，输入 'clear' 清空会话
    """
    agent = get_agent()

    typer.echo("\n" + "="*50)
    typer.echo("DDAgent 交互式对话")
    typer.echo("输入 'quit' 退出，'clear' 清空会话")
    typer.echo("="*50 + "\n")

    while True:
        try:
            user_input = typer.prompt("You")

            if user_input.lower() in ["quit", "exit", "q"]:
                typer.echo("\n再见！")
                break

            if user_input.lower() == "clear":
                agent.clear_session(session)
                typer.echo("会话已清空\n")
                continue

            if not user_input.strip():
                continue

            response = agent.run(user_input, session_id=session)
            typer.echo(f"\nAssistant: {response}\n")

        except KeyboardInterrupt:
            typer.echo("\n\n再见！")
            break
        except Exception as e:
            typer.echo(f"错误：{e}\n")


@app.command("tools")
def list_tools():
    """
    列出所有可用工具
    """
    register_all_tools()
    from tools.base import ToolRegistry

    tools = ToolRegistry.list_tools()

    typer.echo("\n" + "="*50)
    typer.echo(f"可用工具 ({len(tools)} 个)")
    typer.echo("="*50 + "\n")

    for tool in tools:
        typer.echo(f"  {tool.name}")
        typer.echo(f"    描述：{tool.description}")
        schema = tool.get_schema()
        if schema and schema.get("properties"):
            typer.echo(f"    参数：{list(schema.get('properties', {}).keys())}")
        typer.echo()


@app.command("serve")
def serve(
    host: str = typer.Option(settings.api_host, "--host", "-h", help="监听地址"),
    port: int = typer.Option(settings.api_port, "--port", "-p", help="监听端口"),
    reload: bool = typer.Option(False, "--reload", "-r", help="自动重载")
):
    """
    启动 API 服务

    示例:
        ddagent serve -h 0.0.0.0 -p 8000
        ddagent serve --reload
    """
    import uvicorn
    typer.echo(f"\n启动 API 服务 - http://{host}:{port}\n")

    uvicorn.run(
        "interfaces.api.main:app",
        host=host,
        port=port,
        reload=reload
    )


@app.command("status")
def status():
    """
    检查 Agent 状态
    """
    from models.ollama_client import get_ollama_client

    typer.echo("\n" + "="*50)
    typer.echo("DDAgent 状态")
    typer.echo("="*50 + "\n")

    # 检查 Ollama
    client = get_ollama_client()
    available = client.is_available()

    typer.echo(f"Ollama 服务：{'可用' if available else '不可用'}")
    typer.echo(f"  地址：{client.host}")
    typer.echo(f"  模型：{client.model}")

    if available:
        try:
            models = client.list_models()
            typer.echo(f"  本地模型：{', '.join(models) if models else '无'}")
        except:
            pass

    typer.echo()


@app.command("model")
def model_manage(
    action: str = typer.Argument("list", help="操作：list, pull, info"),
    model_name: Optional[str] = typer.Argument(None, help="模型名称")
):
    """
    管理 Ollama 模型

    示例:
        ddagent model list
        ddagent model pull qwen2.5:7b
        ddagent model info qwen2.5:7b
    """
    from models.ollama_client import get_ollama_client

    client = get_ollama_client()

    if action == "list":
        if client.is_available():
            models = client.list_models()
            typer.echo("\n可用模型:\n")
            for model in models:
                typer.echo(f"  - {model}")
            typer.echo()
        else:
            typer.echo("Ollama 服务不可用", err=True)
            raise typer.Exit(code=1)

    elif action == "pull":
        if not model_name:
            typer.echo("请指定模型名称", err=True)
            raise typer.Exit(code=1)

        typer.echo(f"正在拉取模型：{model_name}")
        try:
            client.pull_model(model_name)
            typer.echo(f"模型 {model_name} 拉取完成")
        except Exception as e:
            typer.echo(f"拉取失败：{e}", err=True)
            raise typer.Exit(code=1)

    elif action == "info":
        if not model_name:
            typer.echo("请指定模型名称", err=True)
            raise typer.Exit(code=1)

        typer.echo(f"模型信息：{model_name}")
        # 可以添加更多模型信息查询

    else:
        typer.echo(f"未知操作：{action}", err=True)
        raise typer.Exit(code=1)


@app.command("config")
def show_config():
    """
    显示当前配置
    """
    typer.echo("\n" + "="*50)
    typer.echo("DDAgent 配置")
    typer.echo("="*50 + "\n")

    typer.echo(f"Ollama 主机：{settings.ollama_host}")
    typer.echo(f"Ollama 模型：{settings.ollama_model}")
    typer.echo(f"数据库路径：{settings.database_path}")
    typer.echo(f"API 端口：{settings.api_port}")
    typer.echo(f"日志级别：{settings.log_level}")
    typer.echo()


def main():
    """CLI 主入口"""
    app()


if __name__ == "__main__":
    main()

"""系统工具"""

import subprocess
import platform
import os
from pathlib import Path
from datetime import datetime
from loguru import logger

from tools.base import Tool, ToolInput, ToolResult


class ShellExecuteInput(ToolInput):
    """Shell 命令执行输入"""
    command: str
    timeout: int = 60
    shell: bool = True


class ShellExecuteTool(Tool):
    """Shell 命令执行工具"""

    name = "shell_execute"
    description = "执行 Shell 命令（谨慎使用）"
    input_schema = ShellExecuteInput

    def execute(
        self,
        command: str,
        timeout: int = 60,
        shell: bool = True
    ) -> ToolResult:
        # 安全检查
        dangerous_commands = ["rm -rf", "del /f", "format", "mkfs", "dd if="]
        for dangerous in dangerous_commands:
            if dangerous in command.lower():
                return ToolResult.fail(f"危险命令被阻止：{dangerous}")

        try:
            result = subprocess.run(
                command,
                shell=shell,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            output = {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }

            logger.info(f"执行命令：{command}, 返回码：{result.returncode}")
            return ToolResult.ok(data=output)
        except subprocess.TimeoutExpired:
            logger.error(f"命令执行超时：{command}")
            return ToolResult.fail("命令执行超时")
        except Exception as e:
            logger.error(f"命令执行失败：{e}")
            return ToolResult.fail(str(e))


class SystemInfoInput(ToolInput):
    """系统信息输入（无参数）"""
    pass


class SystemInfoTool(Tool):
    """系统信息工具"""

    name = "system_info"
    description = "获取系统信息"
    input_schema = SystemInfoInput

    def execute(self) -> ToolResult:
        try:
            info = {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "python_version": platform.python_version(),
                "cwd": os.getcwd()
            }

            logger.info("获取系统信息")
            return ToolResult.ok(data=info)
        except Exception as e:
            logger.error(f"获取系统信息失败：{e}")
            return ToolResult.fail(str(e))


class DateTimeInput(ToolInput):
    """日期时间输入（无参数）"""
    format: str = "%Y-%m-%d %H:%M:%S"


class DateTimeTool(Tool):
    """日期时间工具"""

    name = "get_datetime"
    description = "获取当前日期时间"
    input_schema = DateTimeInput

    def execute(self, format: str = "%Y-%m-%d %H:%M:%S") -> ToolResult:
        try:
            now = datetime.now()
            formatted = now.strftime(format)

            logger.info(f"获取当前时间：{formatted}")
            return ToolResult.ok(data={"datetime": formatted, "timestamp": now.timestamp()})
        except Exception as e:
            logger.error(f"获取时间失败：{e}")
            return ToolResult.fail(str(e))


class PathInfoInput(ToolInput):
    """路径信息输入"""
    path: str


class PathInfoTool(Tool):
    """路径信息工具"""

    name = "path_info"
    description = "获取路径信息"
    input_schema = PathInfoInput

    def execute(self, path: str) -> ToolResult:
        try:
            p = Path(path)
            info = {
                "absolute": str(p.absolute()),
                "exists": p.exists(),
                "is_file": p.is_file() if p.exists() else None,
                "is_dir": p.is_dir() if p.exists() else None,
                "parent": str(p.parent) if p.parent else None,
                "name": p.name,
                "stem": p.stem,
                "suffix": p.suffix
            }

            if p.exists() and p.is_file():
                info["size"] = p.stat().st_size

            logger.info(f"获取路径信息：{path}")
            return ToolResult.ok(data=info)
        except Exception as e:
            logger.error(f"获取路径信息失败：{e}")
            return ToolResult.fail(str(e))


def register_system_tools() -> None:
    """注册所有系统工具"""
    from tools.base import ToolRegistry

    ToolRegistry.register(ShellExecuteTool())
    ToolRegistry.register(SystemInfoTool())
    ToolRegistry.register(DateTimeTool())
    ToolRegistry.register(PathInfoTool())

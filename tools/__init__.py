"""Tools package exports and registration helpers."""

from loguru import logger

from tools.base import Tool, ToolInput, ToolRegistry, ToolResult
from tools.database_tools import register_database_tools
from tools.file_tools import register_file_tools
from tools.system_tools import register_system_tools
from tools.web_tools import register_web_tools


def register_all_tools(include_browser: bool = False) -> None:
    """Register built-in tools.

    Browser tools are optional because they require playwright runtime deps.
    """

    register_file_tools()
    register_database_tools()
    register_web_tools()
    register_system_tools()

    if include_browser:
        try:
            from tools.browser_tools import register_browser_tools

            register_browser_tools()
        except Exception as exc:
            logger.warning(f"Browser tools skipped: {exc}")


__all__ = [
    "Tool",
    "ToolInput",
    "ToolResult",
    "ToolRegistry",
    "register_all_tools",
]

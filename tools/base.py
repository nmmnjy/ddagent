"""工具基类定义"""

from abc import ABC, abstractmethod
from typing import Any, Optional
from pydantic import BaseModel, Field
from loguru import logger


class ToolInput(BaseModel):
    """工具输入基类"""
    pass


class ToolResult(BaseModel):
    """工具执行结果"""
    success: bool
    data: Any = None
    error: Optional[str] = None
    message: str = ""

    @classmethod
    def ok(cls, data: Any = None, message: str = "") -> "ToolResult":
        """创建成功结果"""
        return cls(success=True, data=data, message=message)

    @classmethod
    def fail(cls, error: str, data: Any = None) -> "ToolResult":
        """创建失败结果"""
        return cls(success=False, error=error, data=data)


class Tool(ABC):
    """工具基类"""

    name: str = "base_tool"
    description: str = "基础工具"
    input_schema: type[ToolInput] = ToolInput

    def __init__(self):
        self._initialized = False

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """
        执行工具

        Args:
            **kwargs: 工具参数

        Returns:
            执行结果
        """
        pass

    def validate_input(self, **kwargs) -> bool:
        """
        验证输入参数

        Args:
            **kwargs: 输入参数

        Returns:
            是否有效
        """
        try:
            if self.input_schema != ToolInput:
                self.input_schema(**kwargs)
            return True
        except Exception as e:
            logger.warning(f"{self.name} 输入验证失败：{e}")
            return False

    def get_schema(self) -> dict:
        """
        获取工具 Schema（用于 LLM 函数调用）

        Returns:
            JSON Schema
        """
        if self.input_schema != ToolInput:
            return self.input_schema.model_json_schema()
        return {}

    def __repr__(self) -> str:
        return f"Tool(name={self.name}, description={self.description})"


class ToolRegistry:
    """工具注册表"""

    _tools: dict[str, Tool] = {}

    @classmethod
    def register(cls, tool: Tool) -> None:
        """注册工具"""
        cls._tools[tool.name] = tool
        logger.info(f"工具已注册：{tool.name}")

    @classmethod
    def get(cls, name: str) -> Optional[Tool]:
        """获取工具"""
        return cls._tools.get(name)

    @classmethod
    def list_tools(cls) -> list[Tool]:
        """列出所有工具"""
        return list(cls._tools.values())

    @classmethod
    def get_tool_schemas(cls) -> list[dict]:
        """获取所有工具的 Schema"""
        schemas = []
        for tool in cls._tools.values():
            schema = tool.get_schema()
            schemas.append({
                "name": tool.name,
                "description": tool.description,
                "input_schema": schema
            })
        return schemas

    @classmethod
    def clear(cls) -> None:
        """清空注册表"""
        cls._tools = {}

"""消息类型定义"""

from typing import Literal
from pydantic import BaseModel


class Message(BaseModel):
    """对话消息"""
    role: Literal["user", "assistant", "system"]
    content: str


class ChatHistory(BaseModel):
    """聊天历史"""
    messages: list[Message] = []

    def add(self, role: str, content: str) -> None:
        """添加消息"""
        self.messages.append(Message(role=role, content=content))

    def add_user(self, content: str) -> None:
        """添加用户消息"""
        self.add("user", content)

    def add_assistant(self, content: str) -> None:
        """添加助手消息"""
        self.add("assistant", content)

    def clear(self) -> None:
        """清空历史"""
        self.messages = []

    def to_langchain_format(self) -> list[dict]:
        """转换为 LangChain 格式"""
        return [{"role": m.role, "content": m.content} for m in self.messages]

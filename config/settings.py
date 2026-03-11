"""DDAgent 配置管理"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    """DDAgent 配置设置"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # ===== Ollama 配置 =====
    ollama_host: str = Field(
        default="http://localhost:11434",
        description="Ollama 服务地址"
    )
    ollama_model: str = Field(
        default="qwen2.5:7b",
        description="使用的 Ollama 模型"
    )
    ollama_timeout: int = Field(
        default=120,
        description="Ollama 请求超时时间 (秒)"
    )

    # ===== 数据库配置 =====
    database_path: str = Field(
        default="./data/ddagent.db",
        description="SQLite 数据库路径"
    )

    # ===== ChromaDB 配置 =====
    chroma_persist_path: str = Field(
        default="./data/chroma",
        description="ChromaDB 持久化路径"
    )
    chroma_enabled: bool = Field(
        default=False,
        description="是否启用 ChromaDB 向量存储"
    )

    # ===== API 配置 =====
    api_host: str = Field(
        default="0.0.0.0",
        description="API 服务监听地址"
    )
    api_port: int = Field(
        default=8000,
        description="API 服务端口"
    )
    api_key: Optional[str] = Field(
        default=None,
        description="API 密钥"
    )

    # ===== 微信配置 (可选) =====
    wechat_corp_id: Optional[str] = Field(
        default=None,
        description="企业微信 Corp ID"
    )
    wechat_agent_secret: Optional[str] = Field(
        default=None,
        description="企业微信 Agent Secret"
    )

    # ===== 浏览器配置 =====
    browser_headless: bool = Field(
        default=True,
        description="浏览器是否无头模式"
    )
    browser_timeout: int = Field(
        default=30000,
        description="浏览器操作超时 (毫秒)"
    )

    # ===== 日志配置 =====
    log_level: str = Field(
        default="INFO",
        description="日志级别"
    )
    log_file: str = Field(
        default="./logs/ddagent.log",
        description="日志文件路径"
    )

    # ===== 项目根目录 =====
    project_root: Path = Field(
        default_factory=lambda: Path(__file__).parent.parent,
        description="项目根目录"
    )

    def get_database_path(self) -> Path:
        """获取数据库文件的绝对路径"""
        path = Path(self.database_path)
        if not path.is_absolute():
            path = self.project_root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def get_chroma_path(self) -> Path:
        """获取 ChromaDB 持久化目录的绝对路径"""
        path = Path(self.chroma_persist_path)
        if not path.is_absolute():
            path = self.project_root / path
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_log_path(self) -> Path:
        """获取日志文件目录的绝对路径"""
        path = Path(self.log_file)
        if not path.is_absolute():
            path = self.project_root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        return path


# 全局配置实例
settings = Settings()


def get_settings() -> Settings:
    """获取配置实例"""
    return settings

"""配置模块测试"""

import pytest
from pathlib import Path

from config.settings import Settings, get_settings
from config.exceptions import ConfigException


class TestSettings:
    """测试配置设置"""

    def test_default_settings(self):
        """测试默认配置"""
        settings = Settings()

        assert settings.ollama_host == "http://localhost:11434"
        assert settings.ollama_model == "qwen2.5:7b"
        assert settings.api_port == 8000
        assert settings.log_level == "INFO"

    def test_get_database_path(self):
        """测试获取数据库路径"""
        settings = Settings()
        db_path = settings.get_database_path()

        assert isinstance(db_path, Path)
        assert db_path.suffix in [".db", ".sqlite"]

    def test_get_settings_singleton(self):
        """测试配置单例"""
        settings1 = get_settings()
        settings2 = get_settings()

        assert settings1 is settings2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

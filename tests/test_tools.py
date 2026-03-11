"""工具模块测试"""

import pytest
import tempfile
import os
from pathlib import Path

from tools.base import Tool, ToolInput, ToolResult, ToolRegistry
from tools.file_tools import (
    FileReadTool,
    FileWriteTool,
    FileListTool,
    FileReadInput,
    FileWriteInput
)


class TestToolRegistry:
    """测试工具注册表"""

    def setup_method(self):
        """清理注册表"""
        ToolRegistry.clear()

    def test_register_tool(self):
        """测试注册工具"""
        tool = FileReadTool()
        ToolRegistry.register(tool)

        registered = ToolRegistry.get("file_read")
        assert registered is not None
        assert registered.name == "file_read"

    def test_list_tools(self):
        """测试列出工具"""
        ToolRegistry.register(FileReadTool())
        ToolRegistry.register(FileWriteTool())

        tools = ToolRegistry.list_tools()
        assert len(tools) == 2

    def test_get_tool_schemas(self):
        """测试获取工具 Schema"""
        ToolRegistry.register(FileReadTool())

        schemas = ToolRegistry.get_tool_schemas()
        assert len(schemas) == 1
        assert schemas[0]["name"] == "file_read"


class TestFileReadTool:
    """测试文件读取工具"""

    def test_read_file(self):
        """测试读取文件"""
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("Test content")
            temp_path = f.name

        try:
            tool = FileReadTool()
            result = tool.execute(path=temp_path)

            assert result.success is True
            assert result.data["content"] == "Test content"
        finally:
            os.unlink(temp_path)

    def test_read_nonexistent_file(self):
        """测试读取不存在的文件"""
        tool = FileReadTool()
        result = tool.execute(path="/nonexistent/path/file.txt")

        assert result.success is False
        assert "不存在" in result.error


class TestFileWriteTool:
    """测试文件写入工具"""

    def test_write_file(self):
        """测试写入文件"""
        temp_dir = tempfile.mkdtemp()
        temp_path = os.path.join(temp_dir, "test.txt")

        try:
            tool = FileWriteTool()
            result = tool.execute(path=temp_path, content="Test content")

            assert result.success is True

            # 验证文件内容
            with open(temp_path, "r") as f:
                assert f.read() == "Test content"
        finally:
            os.unlink(temp_path)
            os.rmdir(temp_dir)

    def test_append_file(self):
        """测试追加文件"""
        temp_dir = tempfile.mkdtemp()
        temp_path = os.path.join(temp_dir, "test.txt")

        try:
            # 先写入
            with open(temp_path, "w") as f:
                f.write("Initial content")

            # 追加
            tool = FileWriteTool()
            result = tool.execute(
                path=temp_path,
                content=" - Appended",
                append=True
            )

            assert result.success is True

            # 验证文件内容
            with open(temp_path, "r") as f:
                assert f.read() == "Initial content - Appended"
        finally:
            os.unlink(temp_path)
            os.rmdir(temp_dir)


class TestFileListTool:
    """测试文件列表工具"""

    def test_list_directory(self):
        """测试列出目录"""
        temp_dir = tempfile.mkdtemp()

        # 创建测试文件
        for i in range(3):
            Path(os.path.join(temp_dir, f"file{i}.txt")).touch()

        try:
            tool = FileListTool()
            result = tool.execute(path=temp_dir)

            assert result.success is True
            assert result.data["count"] == 3
        finally:
            # 清理
            for f in Path(temp_dir).glob("*"):
                f.unlink()
            os.rmdir(temp_dir)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

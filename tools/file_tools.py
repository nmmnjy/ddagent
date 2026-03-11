"""文件系统工具"""

import os
import shutil
from pathlib import Path
from typing import Optional
from loguru import logger

from tools.base import Tool, ToolInput, ToolResult


class FileReadInput(ToolInput):
    """文件读取输入"""
    path: str
    encoding: str = "utf-8"


class FileReadTool(Tool):
    """文件读取工具"""

    name = "file_read"
    description = "读取文件内容"
    input_schema = FileReadInput

    def execute(self, path: str, encoding: str = "utf-8") -> ToolResult:
        try:
            file_path = Path(path)
            if not file_path.exists():
                return ToolResult.fail(f"文件不存在：{path}")
            if not file_path.is_file():
                return ToolResult.fail(f"不是文件：{path}")

            content = file_path.read_text(encoding=encoding)
            logger.info(f"读取文件：{path}")
            return ToolResult.ok(data={"content": content, "size": len(content)})
        except Exception as e:
            logger.error(f"读取文件失败：{e}")
            return ToolResult.fail(str(e))


class FileWriteInput(ToolInput):
    """文件写入输入"""
    path: str
    content: str
    encoding: str = "utf-8"
    append: bool = False


class FileWriteTool(Tool):
    """文件写入工具"""

    name = "file_write"
    description = "写入文件内容"
    input_schema = FileWriteInput

    def execute(
        self,
        path: str,
        content: str,
        encoding: str = "utf-8",
        append: bool = False
    ) -> ToolResult:
        try:
            file_path = Path(path)
            file_path.parent.mkdir(parents=True, exist_ok=True)

            mode = "a" if append else "w"
            with open(file_path, mode, encoding=encoding) as f:
                f.write(content)

            logger.info(f"写入文件：{path}")
            return ToolResult.ok(message=f"文件已写入：{path}")
        except Exception as e:
            logger.error(f"写入文件失败：{e}")
            return ToolResult.fail(str(e))


class FileListInput(ToolInput):
    """文件列表输入"""
    path: str
    pattern: Optional[str] = None
    recursive: bool = False


class FileListTool(Tool):
    """文件列表工具"""

    name = "file_list"
    description = "列出目录中的文件"
    input_schema = FileListInput

    def execute(
        self,
        path: str,
        pattern: Optional[str] = None,
        recursive: bool = False
    ) -> ToolResult:
        try:
            dir_path = Path(path)
            if not dir_path.exists():
                return ToolResult.fail(f"目录不存在：{path}")
            if not dir_path.is_dir():
                return ToolResult.fail(f"不是目录：{path}")

            if recursive:
                if pattern:
                    files = list(dir_path.rglob(pattern))
                else:
                    files = list(dir_path.rglob("*"))
            else:
                if pattern:
                    files = list(dir_path.glob(pattern))
                else:
                    files = list(dir_path.iterdir())

            files = [f for f in files if f.is_file()]

            result = {
                "path": str(dir_path),
                "files": [
                    {
                        "name": f.name,
                        "path": str(f),
                        "size": f.stat().st_size
                    }
                    for f in files
                ],
                "count": len(files)
            }

            logger.info(f"列出目录：{path}, 文件数：{len(files)}")
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"列出目录失败：{e}")
            return ToolResult.fail(str(e))


class FileSearchInput(ToolInput):
    """文件搜索输入"""
    path: str
    pattern: str
    recursive: bool = True


class FileSearchTool(Tool):
    """文件搜索工具"""

    name = "file_search"
    description = "搜索匹配模式的文件"
    input_schema = FileSearchInput

    def execute(
        self,
        path: str,
        pattern: str,
        recursive: bool = True
    ) -> ToolResult:
        try:
            search_path = Path(path)
            if not search_path.exists():
                return ToolResult.fail(f"路径不存在：{path}")

            if recursive:
                files = list(search_path.rglob(pattern))
            else:
                files = list(search_path.glob(pattern))

            files = [f for f in files if f.is_file()]

            result = {
                "pattern": pattern,
                "files": [str(f) for f in files],
                "count": len(files)
            }

            logger.info(f"搜索文件：{pattern}, 找到：{len(files)}")
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"搜索文件失败：{e}")
            return ToolResult.fail(str(e))


class FileCopyInput(ToolInput):
    """文件复制输入"""
    src: str
    dst: str


class FileCopyTool(Tool):
    """文件复制工具"""

    name = "file_copy"
    description = "复制文件"
    input_schema = FileCopyInput

    def execute(self, src: str, dst: str) -> ToolResult:
        try:
            src_path = Path(src)
            dst_path = Path(dst)

            if not src_path.exists():
                return ToolResult.fail(f"源文件不存在：{src}")

            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dst_path)

            logger.info(f"复制文件：{src} -> {dst}")
            return ToolResult.ok(message=f"文件已复制：{src} -> {dst}")
        except Exception as e:
            logger.error(f"复制文件失败：{e}")
            return ToolResult.fail(str(e))


class FileMoveInput(ToolInput):
    """文件移动输入"""
    src: str
    dst: str


class FileMoveTool(Tool):
    """文件移动工具"""

    name = "file_move"
    description = "移动文件"
    input_schema = FileMoveInput

    def execute(self, src: str, dst: str) -> ToolResult:
        try:
            src_path = Path(src)
            dst_path = Path(dst)

            if not src_path.exists():
                return ToolResult.fail(f"源文件不存在：{src}")

            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(src_path, dst_path)

            logger.info(f"移动文件：{src} -> {dst}")
            return ToolResult.ok(message=f"文件已移动：{src} -> {dst}")
        except Exception as e:
            logger.error(f"移动文件失败：{e}")
            return ToolResult.fail(str(e))


class FileDeleteInput(ToolInput):
    """文件删除输入"""
    path: str


class FileDeleteTool(Tool):
    """文件删除工具"""

    name = "file_delete"
    description = "删除文件"
    input_schema = FileDeleteInput

    def execute(self, path: str) -> ToolResult:
        try:
            file_path = Path(path)
            if not file_path.exists():
                return ToolResult.fail(f"文件不存在：{path}")

            file_path.unlink()
            logger.info(f"删除文件：{path}")
            return ToolResult.ok(message=f"文件已删除：{path}")
        except Exception as e:
            logger.error(f"删除文件失败：{e}")
            return ToolResult.fail(str(e))


def register_file_tools() -> None:
    """注册所有文件工具"""
    from tools.base import ToolRegistry

    ToolRegistry.register(FileReadTool())
    ToolRegistry.register(FileWriteTool())
    ToolRegistry.register(FileListTool())
    ToolRegistry.register(FileSearchTool())
    ToolRegistry.register(FileCopyTool())
    ToolRegistry.register(FileMoveTool())
    ToolRegistry.register(FileDeleteTool())

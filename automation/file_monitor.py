"""文件监控器"""

import time
from pathlib import Path
from typing import Optional, Callable, list
from watchdog.observers import Observer
from watchdog.events import (
    FileSystemEventHandler,
    FileCreatedEvent,
    FileModifiedEvent,
    FileDeletedEvent,
    FileMovedEvent
)
from loguru import logger

from config.exceptions import DDAgentException


class FileEventHandler(FileSystemEventHandler):
    """文件事件处理器"""

    def __init__(
        self,
        on_create: Optional[Callable] = None,
        on_modify: Optional[Callable] = None,
        on_delete: Optional[Callable] = None,
        on_move: Optional[Callable] = None
    ):
        """
        初始化文件事件处理器

        Args:
            on_create: 文件创建回调
            on_modify: 文件修改回调
            on_delete: 文件删除回调
            on_move: 文件移动回调
        """
        super().__init__()
        self.on_create = on_create
        self.on_modify = on_modify
        self.on_delete = on_delete
        self.on_move = on_move

    def on_created(self, event):
        """文件创建事件"""
        if not event.is_directory and self.on_create:
            logger.info(f"文件创建：{event.src_path}")
            try:
                self.on_create(event.src_path)
            except Exception as e:
                logger.error(f"处理文件创建事件失败：{e}")

    def on_modified(self, event):
        """文件修改事件"""
        if not event.is_directory and self.on_modify:
            logger.info(f"文件修改：{event.src_path}")
            try:
                self.on_modify(event.src_path)
            except Exception as e:
                logger.error(f"处理文件修改事件失败：{e}")

    def on_deleted(self, event):
        """文件删除事件"""
        if not event.is_directory and self.on_delete:
            logger.info(f"文件删除：{event.src_path}")
            try:
                self.on_delete(event.src_path)
            except Exception as e:
                logger.error(f"处理文件删除事件失败：{e}")

    def on_moved(self, event):
        """文件移动事件"""
        if not event.is_directory and self.on_move:
            logger.info(f"文件移动：{event.src_path} -> {event.dest_path}")
            try:
                self.on_move(event.src_path, event.dest_path)
            except Exception as e:
                logger.error(f"处理文件移动事件失败：{e}")


class FileMonitor:
    """文件监控器"""

    def __init__(self):
        """初始化文件监控器"""
        self.observer: Optional[Observer] = None
        self.handlers: list[FileEventHandler] = []
        self._watch_paths: list[str] = []

        logger.info("文件监控器初始化完成")

    def add_handler(
        self,
        on_create: Optional[Callable] = None,
        on_modify: Optional[Callable] = None,
        on_delete: Optional[Callable] = None,
        on_move: Optional[Callable] = None
    ) -> FileEventHandler:
        """
        添加文件事件处理器

        Args:
            on_create: 文件创建回调
            on_modify: 文件修改回调
            on_delete: 文件删除回调
            on_move: 文件移动回调

        Returns:
            事件处理器
        """
        handler = FileEventHandler(
            on_create=on_create,
            on_modify=on_modify,
            on_delete=on_delete,
            on_move=on_move
        )
        self.handlers.append(handler)

        if self.observer:
            for watch_path in self._watch_paths:
                self.observer.add_handler(handler, watch_path)

        logger.info(f"添加文件事件处理器")
        return handler

    def remove_handler(self, handler: FileEventHandler) -> bool:
        """移除事件处理器"""
        if handler in self.handlers:
            self.handlers.remove(handler)
            logger.info("移除文件事件处理器")
            return True
        return False

    def start(self, watch_paths: list[str]) -> None:
        """
        启动文件监控

        Args:
            watch_paths: 监控路径列表
        """
        try:
            self.observer = Observer()

            for path in watch_paths:
                watch_path = Path(path)
                if not watch_path.exists():
                    logger.warning(f"监控路径不存在：{path}")
                    continue

                for handler in self.handlers:
                    self.observer.add_handler(handler, str(watch_path))

                self._watch_paths.append(str(watch_path))
                logger.info(f"添加监控路径：{path}")

            self.observer.start()
            logger.info(f"文件监控已启动，监控 {len(self._watch_paths)} 个路径")

        except Exception as e:
            logger.error(f"启动文件监控失败：{e}")
            raise DDAgentException(f"启动监控失败：{str(e)}")

    def stop(self) -> None:
        """停止文件监控"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.observer = None
            logger.info("文件监控已停止")

    def wait(self) -> None:
        """等待监控事件"""
        if self.observer:
            try:
                while self.observer.is_alive():
                    self.observer.join(timeout=1)
            except KeyboardInterrupt:
                logger.info("收到中断信号，停止监控")
                self.stop()


# 全局实例
_monitor: Optional[FileMonitor] = None


def get_monitor() -> FileMonitor:
    """获取监控器实例"""
    global _monitor
    if _monitor is None:
        _monitor = FileMonitor()
    return _monitor


def start_monitoring(
    paths: list[str],
    on_create: Optional[Callable] = None,
    on_modify: Optional[Callable] = None,
    on_delete: Optional[Callable] = None,
    on_move: Optional[Callable] = None
) -> FileMonitor:
    """
    启动文件监控（便捷函数）

    Args:
        paths: 监控路径列表
        on_create: 文件创建回调
        on_modify: 文件修改回调
        on_delete: 文件删除回调
        on_move: 文件移动回调

    Returns:
        监控器实例
    """
    monitor = get_monitor()
    monitor.add_handler(
        on_create=on_create,
        on_modify=on_modify,
        on_delete=on_delete,
        on_move=on_move
    )
    monitor.start(paths)
    return monitor

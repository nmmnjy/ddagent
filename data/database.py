"""数据库连接管理器"""

import sqlite3
from typing import Optional, Any
from contextlib import contextmanager
from pathlib import Path
from loguru import logger

from config.settings import settings
from config.exceptions import DatabaseException


class DatabaseManager:
    """数据库管理器"""

    def __init__(self, db_path: Optional[str] = None):
        """
        初始化数据库管理器

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = Path(db_path) if db_path else settings.get_database_path()
        self._init_database()

    def _init_database(self) -> None:
        """初始化数据库"""
        logger.info(f"初始化数据库：{self.db_path}")

        # 确保目录存在
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # 创建必要的表
        with self.get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agent_sessions (
                    session_id TEXT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    message_count INTEGER DEFAULT 0
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS agent_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    role TEXT,
                    content TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS tool_executions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    tool_name TEXT,
                    arguments TEXT,
                    result TEXT,
                    error TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
                )
            """)

            # 创建索引
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_session
                ON agent_messages(session_id)
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_executions_session
                ON tool_executions(session_id)
            """)

        logger.info("数据库初始化完成")

    @contextmanager
    def get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def create_session(self, session_id: str) -> bool:
        """创建会话"""
        try:
            with self.get_connection() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO agent_sessions (session_id) VALUES (?)",
                    (session_id,)
                )
            logger.debug(f"创建会话：{session_id}")
            return True
        except Exception as e:
            logger.error(f"创建会话失败：{e}")
            raise DatabaseException(str(e))

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str
    ) -> bool:
        """添加消息"""
        try:
            with self.get_connection() as conn:
                conn.execute(
                    "INSERT INTO agent_messages (session_id, role, content) VALUES (?, ?, ?)",
                    (session_id, role, content)
                )
                conn.execute(
                    "UPDATE agent_sessions SET message_count = message_count + 1, updated_at = CURRENT_TIMESTAMP WHERE session_id = ?",
                    (session_id,)
                )
            logger.debug(f"添加消息到会话 {session_id}: {role}")
            return True
        except Exception as e:
            logger.error(f"添加消息失败：{e}")
            raise DatabaseException(str(e))

    def add_tool_execution(
        self,
        session_id: str,
        tool_name: str,
        arguments: dict,
        result: Any = None,
        error: str = None
    ) -> bool:
        """添加工具执行记录"""
        try:
            import json
            with self.get_connection() as conn:
                conn.execute(
                    """INSERT INTO tool_executions
                       (session_id, tool_name, arguments, result, error)
                       VALUES (?, ?, ?, ?, ?)""",
                    (session_id, tool_name,
                     json.dumps(arguments),
                     json.dumps(result) if result else None,
                     error)
                )
            logger.debug(f"记录工具执行：{tool_name}")
            return True
        except Exception as e:
            logger.error(f"记录工具执行失败：{e}")
            raise DatabaseException(str(e))

    def get_session(self, session_id: str) -> Optional[dict]:
        """获取会话信息"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(
                    "SELECT * FROM agent_sessions WHERE session_id = ?",
                    (session_id,)
                )
                row = cursor.fetchone()
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error(f"获取会话失败：{e}")
            raise DatabaseException(str(e))

    def get_messages(self, session_id: str, limit: int = 100) -> list[dict]:
        """获取会话消息"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(
                    """SELECT * FROM agent_messages
                       WHERE session_id = ?
                       ORDER BY timestamp DESC
                       LIMIT ?""",
                    (session_id, limit)
                )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"获取消息失败：{e}")
            raise DatabaseException(str(e))

    def get_tool_executions(
        self,
        session_id: str,
        limit: int = 50
    ) -> list[dict]:
        """获取工具执行记录"""
        try:
            import json
            with self.get_connection() as conn:
                cursor = conn.execute(
                    """SELECT * FROM tool_executions
                       WHERE session_id = ?
                       ORDER BY timestamp DESC
                       LIMIT ?""",
                    (session_id, limit)
                )
                results = []
                for row in cursor.fetchall():
                    row_dict = dict(row)
                    try:
                        row_dict["arguments"] = json.loads(row_dict["arguments"])
                        if row_dict["result"]:
                            row_dict["result"] = json.loads(row_dict["result"])
                    except:
                        pass
                    results.append(row_dict)
                return results
        except Exception as e:
            logger.error(f"获取工具执行记录失败：{e}")
            raise DatabaseException(str(e))

    def list_sessions(self, limit: int = 100) -> list[dict]:
        """列出所有会话"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(
                    """SELECT * FROM agent_sessions
                       ORDER BY updated_at DESC
                       LIMIT ?""",
                    (limit,)
                )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"列出会话失败：{e}")
            raise DatabaseException(str(e))

    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        try:
            with self.get_connection() as conn:
                conn.execute(
                    "DELETE FROM agent_sessions WHERE session_id = ?",
                    (session_id,)
                )
                conn.execute(
                    "DELETE FROM agent_messages WHERE session_id = ?",
                    (session_id,)
                )
                conn.execute(
                    "DELETE FROM tool_executions WHERE session_id = ?",
                    (session_id,)
                )
            logger.debug(f"删除会话：{session_id}")
            return True
        except Exception as e:
            logger.error(f"删除会话失败：{e}")
            raise DatabaseException(str(e))

    def clear_all(self) -> bool:
        """清空所有数据"""
        try:
            with self.get_connection() as conn:
                conn.execute("DELETE FROM tool_executions")
                conn.execute("DELETE FROM agent_messages")
                conn.execute("DELETE FROM agent_sessions")
            logger.info("清空所有数据")
            return True
        except Exception as e:
            logger.error(f"清空数据失败：{e}")
            raise DatabaseException(str(e))


# 全局实例
_db_manager: Optional[DatabaseManager] = None


def get_database_manager() -> DatabaseManager:
    """获取数据库管理器实例"""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager

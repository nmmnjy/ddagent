"""数据库工具"""

import sqlite3
from typing import Optional, Any
from pathlib import Path
from loguru import logger

from config.settings import settings
from tools.base import Tool, ToolInput, ToolResult


class DatabaseQueryInput(ToolInput):
    """数据库查询输入"""
    query: str
    params: Optional[dict] = None
    database: Optional[str] = None


class DatabaseQueryTool(Tool):
    """数据库查询工具"""

    name = "db_query"
    description = "执行 SQL 查询（只读）"
    input_schema = DatabaseQueryInput

    def execute(
        self,
        query: str,
        params: Optional[dict] = None,
        database: Optional[str] = None
    ) -> ToolResult:
        # 安全检查：只允许 SELECT
        query_upper = query.strip().upper()
        if not query_upper.startswith("SELECT"):
            return ToolResult.fail("只允许执行 SELECT 查询")

        # 禁止危险操作
        dangerous_keywords = ["DROP", "DELETE", "TRUNCATE", "ALTER", "INSERT", "UPDATE"]
        for keyword in dangerous_keywords:
            if keyword in query_upper:
                return ToolResult.fail(f"不允许的操作：{keyword}")

        try:
            db_path = database or settings.get_database_path()
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []

            result = {
                "columns": columns,
                "rows": [dict(row) for row in rows],
                "count": len(rows)
            }

            conn.close()
            logger.info(f"执行查询，返回 {len(rows)} 行")
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"查询失败：{e}")
            return ToolResult.fail(str(e))


class DatabaseExecuteInput(ToolInput):
    """数据库执行输入"""
    query: str
    params: Optional[dict] = None
    database: Optional[str] = None


class DatabaseExecuteTool(Tool):
    """数据库执行工具（写操作）"""

    name = "db_execute"
    description = "执行 SQL 写操作（INSERT/UPDATE/DELETE）"
    input_schema = DatabaseExecuteInput

    def execute(
        self,
        query: str,
        params: Optional[dict] = None,
        database: Optional[str] = None
    ) -> ToolResult:
        try:
            db_path = database or settings.get_database_path()
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()

            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            conn.commit()
            affected = cursor.rowcount
            conn.close()

            logger.info(f"执行写操作，影响 {affected} 行")
            return ToolResult.ok(data={"affected_rows": affected})
        except Exception as e:
            logger.error(f"执行失败：{e}")
            return ToolResult.fail(str(e))


class DatabaseListTablesInput(ToolInput):
    """列出表输入"""
    database: Optional[str] = None


class DatabaseListTablesTool(Tool):
    """列出数据库表"""

    name = "db_list_tables"
    description = "列出数据库中的所有表"
    input_schema = DatabaseListTablesInput

    def execute(self, database: Optional[str] = None) -> ToolResult:
        try:
            db_path = database or settings.get_database_path()
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()

            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row[0] for row in cursor.fetchall()]
            conn.close()

            logger.info(f"找到 {len(tables)} 个表")
            return ToolResult.ok(data={"tables": tables, "count": len(tables)})
        except Exception as e:
            logger.error(f"列出表失败：{e}")
            return ToolResult.fail(str(e))


class DatabaseDescribeTableInput(ToolInput):
    """描述表输入"""
    table: str
    database: Optional[str] = None


class DatabaseDescribeTableTool(Tool):
    """描述表结构"""

    name = "db_describe_table"
    description = "获取表结构信息"
    input_schema = DatabaseDescribeTableInput

    def execute(
        self,
        table: str,
        database: Optional[str] = None
    ) -> ToolResult:
        try:
            db_path = database or settings.get_database_path()
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()

            cursor.execute(f"PRAGMA table_info({table})")
            columns = [
                {
                    "cid": row[0],
                    "name": row[1],
                    "type": row[2],
                    "notnull": bool(row[3]),
                    "default": row[4],
                    "pk": bool(row[5])
                }
                for row in cursor.fetchall()
            ]
            conn.close()

            logger.info(f"表 {table} 有 {len(columns)} 列")
            return ToolResult.ok(data={"table": table, "columns": columns})
        except Exception as e:
            logger.error(f"描述表失败：{e}")
            return ToolResult.fail(str(e))


def register_database_tools() -> None:
    """注册所有数据库工具"""
    from tools.base import ToolRegistry

    ToolRegistry.register(DatabaseQueryTool())
    ToolRegistry.register(DatabaseExecuteTool())
    ToolRegistry.register(DatabaseListTablesTool())
    ToolRegistry.register(DatabaseDescribeTableTool())

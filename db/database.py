# -*- coding: utf-8 -*-
"""
数据库管理模块

提供 SQLite 数据库的初始化、连接管理和通用 CRUD 操作。
所有数据持久化操作均通过 DatabaseManager 统一调度，
确保线程安全和连接复用。
"""

import json
import logging
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator, Optional

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    SQLite 数据库统一管理器

    职责：
    - 数据库文件初始化与表结构创建
    - 提供线程安全的连接上下文管理
    - 通用的插入、查询、更新、删除操作
    - JSON 字段的序列化与反序列化
    """

    # ------------------------------------------------------------------ #
    #  默认数据库路径：项目根目录 / data / magicmusic.db
    # ------------------------------------------------------------------ #
    # 使用当前工作目录作为基准，确保打包后也能正确找到数据库
    _DEFAULT_DB_DIR = Path.cwd() / "data"
    _DEFAULT_DB_NAME = "magicmusic.db"

    def __init__(self, db_path: Optional[str] = None) -> None:
        """
        初始化数据库管理器

        参数:
            db_path: 数据库文件的完整路径。
                     若为 None，则使用默认路径 data/magicmusic.db
        """
        if db_path is None:
            self._db_dir = self._DEFAULT_DB_DIR
            self._db_path = self._db_dir / self._DEFAULT_DB_NAME
        else:
            self._db_path = Path(db_path)
            self._db_dir = self._db_path.parent

        # 确保数据目录存在
        self._db_dir.mkdir(parents=True, exist_ok=True)

        # 线程本地存储，用于每个线程维护独立的连接
        self._local = threading.local()

        # 初始化数据库表结构
        self._init_tables()

        logger.info("数据库管理器初始化完成，数据库路径: %s", self._db_path)

    # ================================================================== #
    #  连接管理
    # ================================================================== #

    def _get_connection(self) -> sqlite3.Connection:
        """
        获取当前线程的数据库连接（惰性创建）

        返回:
            当前线程专属的 sqlite3.Connection 实例
        """
        if not hasattr(self._local, "connection") or self._local.connection is None:
            conn = sqlite3.connect(str(self._db_path))
            # 启用外键约束
            conn.execute("PRAGMA foreign_keys = ON")
            # 以字典形式返回查询结果
            conn.row_factory = sqlite3.Row
            self._local.connection = conn
        return self._local.connection

    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """
        上下文管理器：获取数据库连接并自动提交/回滚

        用法:
            with db.get_connection() as conn:
                conn.execute("INSERT INTO ...")

        异常时自动回滚，正常退出时自动提交。
        """
        conn = self._get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def close(self) -> None:
        """关闭当前线程的数据库连接"""
        if hasattr(self._local, "connection") and self._local.connection is not None:
            self._local.connection.close()
            self._local.connection = None
            logger.debug("数据库连接已关闭")

    # ================================================================== #
    #  表结构初始化
    # ================================================================== #

    def _init_tables(self) -> None:
        """
        创建所有必要的数据库表

        表清单：
        - memory_global      用户全局记忆
        - memory_project     项目级共享记忆
        - memory_agent       Agent 私有工作记忆
        - memory_session     会话级短期记忆
        - decision_log       决策日志
        - projects           项目信息
        - agents             Agent 配置
        - skills             Skill 配置
        - mcp_configs        MCP 配置
        - agent_skill_map    Agent-Skill 映射
        - api_providers      AI 服务商配置
        - chat_history       对话历史
        """
        with self.get_connection() as conn:
            # ---- 用户全局记忆 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_global (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    key         TEXT    NOT NULL UNIQUE,
                    value       TEXT    NOT NULL,
                    data_type   TEXT    NOT NULL DEFAULT 'confirmed',
                    updated_by  TEXT    NOT NULL DEFAULT 'system',
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)

            # ---- 项目级共享记忆 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_project (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id  TEXT    NOT NULL,
                    key         TEXT    NOT NULL,
                    value       TEXT    NOT NULL,
                    data_type   TEXT    NOT NULL DEFAULT 'confirmed',
                    updated_by  TEXT    NOT NULL DEFAULT 'system',
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    UNIQUE(project_id, key)
                )
            """)

            # ---- Agent 私有工作记忆 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_agent (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_name  TEXT    NOT NULL,
                    project_id  TEXT    NOT NULL,
                    key         TEXT    NOT NULL,
                    value       TEXT    NOT NULL,
                    data_type   TEXT    NOT NULL DEFAULT 'draft',
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    UNIQUE(agent_name, project_id, key)
                )
            """)

            # ---- 会话级短期记忆 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_session (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id  TEXT    NOT NULL,
                    key         TEXT    NOT NULL,
                    value       TEXT    NOT NULL,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    UNIQUE(session_id, key)
                )
            """)

            # ---- 决策日志 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS decision_log (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id  TEXT    NOT NULL,
                    agent_name  TEXT    NOT NULL,
                    decision    TEXT    NOT NULL,
                    reason      TEXT    NOT NULL DEFAULT '',
                    status      TEXT    NOT NULL DEFAULT 'pending',
                    impact      TEXT    NOT NULL DEFAULT '',
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)

            # ---- 项目信息 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id  TEXT    NOT NULL UNIQUE,
                    title       TEXT    NOT NULL DEFAULT '',
                    theme       TEXT    NOT NULL DEFAULT '',
                    mood        TEXT    NOT NULL DEFAULT '[]',
                    references_ TEXT    NOT NULL DEFAULT '[]',
                    music_params TEXT   NOT NULL DEFAULT '{}',
                    confirmed   TEXT    NOT NULL DEFAULT '{}',
                    status      TEXT    NOT NULL DEFAULT 'active',
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)

            # ---- Agent 配置 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL UNIQUE,
                    role        TEXT    NOT NULL DEFAULT '',
                    config      TEXT    NOT NULL DEFAULT '{}',
                    enabled     INTEGER NOT NULL DEFAULT 1,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)

            # ---- Skill 配置 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS skills (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL UNIQUE,
                    description TEXT    NOT NULL DEFAULT '',
                    config      TEXT    NOT NULL DEFAULT '{}',
                    enabled     INTEGER NOT NULL DEFAULT 1,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)

            # ---- MCP 配置 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS mcp_configs (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL UNIQUE,
                    description TEXT    NOT NULL DEFAULT '',
                    transport_type TEXT NOT NULL DEFAULT 'stdio',
                    command     TEXT    NOT NULL DEFAULT '',
                    args        TEXT    NOT NULL DEFAULT '[]',
                    url         TEXT    NOT NULL DEFAULT '',
                    headers     TEXT    NOT NULL DEFAULT '{}',
                    env_vars    TEXT    NOT NULL DEFAULT '{}',
                    is_default  INTEGER NOT NULL DEFAULT 0,
                    enabled     INTEGER NOT NULL DEFAULT 1,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)

            # ---- Agent-Skill 映射 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agent_skill_map (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_name  TEXT    NOT NULL,
                    skill_name  TEXT    NOT NULL,
                    UNIQUE(agent_name, skill_name)
                )
            """)

            # ---- AI 服务商配置 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS api_providers (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL UNIQUE,
                    provider_type TEXT  NOT NULL DEFAULT 'llm',
                    config      TEXT    NOT NULL DEFAULT '{}',
                    enabled     INTEGER NOT NULL DEFAULT 1,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)

            # ---- 对话历史 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_history (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id  TEXT    NOT NULL,
                    project_id  TEXT    NOT NULL DEFAULT '',
                    role        TEXT    NOT NULL,
                    agent_name  TEXT    NOT NULL DEFAULT '',
                    content     TEXT    NOT NULL,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)

        logger.info("数据库表结构初始化完成")

    # ================================================================== #
    #  通用 CRUD 操作
    # ================================================================== #

    def insert(
        self,
        table: str,
        data: dict[str, Any],
    ) -> int:
        """
        向指定表插入一条记录

        参数:
            table: 表名
            data:  字段名 -> 值 的字典（值中的 dict/list 会自动序列化为 JSON）

        返回:
            新插入记录的 rowid
        """
        # 自动将 dict / list 值序列化为 JSON 字符串
        processed = {
            k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
            for k, v in data.items()
        }
        columns = ", ".join(processed.keys())
        placeholders = ", ".join(["?"] * len(processed))
        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"

        with self.get_connection() as conn:
            cursor = conn.execute(sql, list(processed.values()))
            row_id = cursor.lastrowid or 0
            logger.debug("插入记录到 %s，rowid=%d", table, row_id)
            return row_id

    def upsert(
        self,
        table: str,
        data: dict[str, Any],
        conflict_columns: list[str],
    ) -> int:
        """
        插入或更新（INSERT OR REPLACE 语义）

        当 conflict_columns 指定的列出现冲突时，执行更新。

        参数:
            table:            表名
            data:             字段名 -> 值
            conflict_columns: 冲突判断列

        返回:
            受影响的 rowid
        """
        processed = {
            k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
            for k, v in data.items()
        }
        columns = ", ".join(processed.keys())
        placeholders = ", ".join(["?"] * len(processed))
        conflict = ", ".join(conflict_columns)

        # 构建 SET 子句：排除冲突列本身
        update_cols = [c for c in processed.keys() if c not in conflict_columns]
        set_clause = ", ".join(f"{c} = excluded.{c}" for c in update_cols)

        if set_clause:
            sql = (
                f"INSERT INTO {table} ({columns}) VALUES ({placeholders}) "
                f"ON CONFLICT({conflict}) DO UPDATE SET {set_clause}"
            )
        else:
            sql = (
                f"INSERT INTO {table} ({columns}) VALUES ({placeholders}) "
                f"ON CONFLICT({conflict}) DO NOTHING"
            )

        with self.get_connection() as conn:
            cursor = conn.execute(sql, list(processed.values()))
            row_id = cursor.lastrowid or 0
            logger.debug("upsert 到 %s，rowid=%d", table, row_id)
            return row_id

    def query(
        self,
        table: str,
        conditions: Optional[dict[str, Any]] = None,
        order_by: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        """
        条件查询

        参数:
            table:      表名
            conditions: WHERE 条件（字段名 -> 值，多个条件用 AND 连接）
            order_by:   排序子句，如 "created_at DESC"
            limit:      最大返回条数

        返回:
            查询结果的字典列表
        """
        sql = f"SELECT * FROM {table}"
        params: list[Any] = []

        if conditions:
            where_parts = [f"{k} = ?" for k in conditions.keys()]
            sql += " WHERE " + " AND ".join(where_parts)
            params.extend(conditions.values())

        if order_by:
            sql += f" ORDER BY {order_by}"

        if limit is not None:
            sql += f" LIMIT {limit}"

        with self.get_connection() as conn:
            cursor = conn.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def query_sql(
        self,
        sql: str,
        params: Optional[list[Any]] = None,
    ) -> list[dict[str, Any]]:
        """
        执行自定义 SQL 查询

        参数:
            sql:    SQL 语句
            params: 参数列表

        返回:
            查询结果的字典列表
        """
        with self.get_connection() as conn:
            cursor = conn.execute(sql, params or [])
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def update(
        self,
        table: str,
        data: dict[str, Any],
        conditions: dict[str, Any],
    ) -> int:
        """
        更新记录

        参数:
            table:      表名
            data:       需要更新的字段
            conditions: WHERE 条件

        返回:
            受影响的行数
        """
        processed = {
            k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
            for k, v in data.items()
        }
        set_clause = ", ".join(f"{k} = ?" for k in processed.keys())
        where_clause = " AND ".join(f"{k} = ?" for k in conditions.keys())
        sql = f"UPDATE {table} SET {set_clause} WHERE {where_clause}"
        params = list(processed.values()) + list(conditions.values())

        with self.get_connection() as conn:
            cursor = conn.execute(sql, params)
            logger.debug("更新 %s，影响 %d 行", table, cursor.rowcount)
            return cursor.rowcount

    def delete(
        self,
        table: str,
        conditions: dict[str, Any],
    ) -> int:
        """
        删除记录

        参数:
            table:      表名
            conditions: WHERE 条件

        返回:
            受影响的行数
        """
        sql = f"DELETE FROM {table}"
        params: list[Any] = []

        if conditions:
            where_clause = " AND ".join(f"{k} = ?" for k in conditions.keys())
            sql += f" WHERE {where_clause}"
            params = list(conditions.values())

        with self.get_connection() as conn:
            cursor = conn.execute(sql, params)
            logger.debug("从 %s 删除 %d 行", table, cursor.rowcount)
            return cursor.rowcount

    # ================================================================== #
    #  JSON 辅助
    # ================================================================== #

    # ================================================================== #
    #  项目管理便捷方法
    # ================================================================== #

    def create_project(self, data: dict[str, Any]) -> str:
        """
        创建新项目

        参数:
            data: 项目数据，包含 title, description, genre 等

        返回:
            项目 ID
        """
        import uuid

        project_id = data.get("id", f"proj_{uuid.uuid4().hex[:12]}")
        self.insert(
            "projects",
            {
                "project_id": project_id,
                "title": data.get("title", ""),
                "theme": data.get("description", ""),
                "music_params": json.dumps(
                    {
                        "genre": data.get("genre", ""),
                    },
                    ensure_ascii=False,
                ),
                "created_at": data.get("created_at", ""),
            },
        )
        return project_id

    def get_all_projects(self) -> list[dict[str, Any]]:
        """获取所有项目列表"""
        rows = self.query("projects", order_by="created_at DESC")
        result = []
        for row in rows:
            params = self.parse_json(row.get("music_params", "{}"), {})
            result.append(
                {
                    "id": row["project_id"],
                    "title": row["title"],
                    "genre": params.get("genre", ""),
                    "created_at": row.get("created_at", ""),
                    "status": row.get("status", "active"),
                }
            )
        return result

    def get_project(self, project_id: str) -> Optional[dict[str, Any]]:
        """获取单个项目详情"""
        rows = self.query("projects", {"project_id": project_id}, limit=1)
        return dict(rows[0]) if rows else None

    def delete_project(self, project_id: str) -> None:
        """删除项目及其关联数据"""
        self.delete("projects", {"project_id": project_id})
        self.delete("chat_history", {"project_id": project_id})
        self.delete("memory_project", {"project_id": project_id})
        self.delete("memory_agent", {"project_id": project_id})
        self.delete("decision_log", {"project_id": project_id})

    # ================================================================== #
    #  对话历史便捷方法
    # ================================================================== #

    def add_chat_message(
        self,
        project_id: str,
        sender: str,
        message: str,
        is_user: bool = False,
        session_id: str = "default",
    ) -> int:
        """
        添加一条对话记录

        参数:
            project_id: 项目 ID
            sender: 发送者名称
            message: 消息内容
            is_user: 是否为用户消息
            session_id: 会话 ID
        """
        return self.insert(
            "chat_history",
            {
                "session_id": session_id,
                "project_id": project_id,
                "role": "user" if is_user else "assistant",
                "agent_name": sender,
                "content": message,
            },
        )

    def get_chat_history(
        self,
        project_id: str,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """
        获取项目的对话历史

        参数:
            project_id: 项目 ID
            limit: 最大返回条数
        """
        rows = self.query(
            "chat_history",
            {"project_id": project_id},
            order_by="created_at ASC",
            limit=limit,
        )
        return [
            {
                "sender": row["agent_name"],
                "message": row["content"],
                "is_user": row["role"] == "user",
                "timestamp": row.get("created_at", ""),
            }
            for row in rows
        ]

    # ================================================================== #
    #  API 服务商便捷方法
    # ================================================================== #

    def get_api_providers(
        self, provider_type: Optional[str] = None, enabled_only: bool = True
    ) -> list[dict[str, Any]]:
        """获取 API 服务商列表"""
        conditions: dict[str, Any] = {}
        if provider_type:
            conditions["provider_type"] = provider_type
        if enabled_only:
            conditions["enabled"] = 1
        rows = self.query("api_providers", conditions if conditions else None)
        result = []
        for row in rows:
            item = dict(row)
            item["config"] = self.parse_json(item.get("config", "{}"), {})
            result.append(item)
        return result

    def save_api_provider(self, data: dict[str, Any]) -> int:
        """保存或更新 API 服务商配置"""
        return self.upsert(
            "api_providers",
            {
                "name": data["name"],
                "provider_type": data.get("provider_type", "llm"),
                "config": data.get("config", {}),
                "enabled": 1 if data.get("enabled", True) else 0,
            },
            conflict_columns=["name"],
        )

    # ================================================================== #
    #  Agent 配置便捷方法
    # ================================================================== #

    def get_all_agents(self) -> list[dict[str, Any]]:
        """获取所有 Agent 配置"""
        rows = self.query("agents", order_by="id ASC")
        result = []
        for row in rows:
            item = dict(row)
            item["config"] = self.parse_json(item.get("config", "{}"), {})
            result.append(item)
        return result

    def get_agent_by_name(self, name: str) -> Optional[dict[str, Any]]:
        """获取指定名称的 Agent 配置"""
        rows = self.query("agents", {"name": name}, limit=1)
        if not rows:
            return None
        item = dict(rows[0])
        item["config"] = self.parse_json(item.get("config", "{}"), {})
        return item

    def save_agent(self, data: dict[str, Any]) -> int:
        """
        保存或更新 Agent 配置

        参数:
            data: Agent 配置字典，必须包含 name 字段
                  其余属性存储在 config JSON 中
        """
        name = data["name"]
        role = data.get("role", "")
        enabled = 1 if data.get("enabled", True) else 0

        # 将完整属性存入 config
        config_data = {
            k: v
            for k, v in data.items()
            if k
            not in (
                "name",
                "role",
                "enabled",
                "id",
                "created_at",
                "updated_at",
                "config",
            )
        }
        # 如果 data 中有 config 子字典，合并进来
        if "config" in data and isinstance(data["config"], dict):
            config_data.update(data["config"])

        return self.upsert(
            "agents",
            {
                "name": name,
                "role": role,
                "config": config_data,
                "enabled": enabled,
            },
            conflict_columns=["name"],
        )

    def delete_agent(self, name: str) -> int:
        """删除 Agent 配置"""
        self.delete("agent_skill_map", {"agent_name": name})
        return self.delete("agents", {"name": name})

    def save_all_agents(self, agents_data: list[dict[str, Any]]) -> None:
        """
        批量保存 Agent 配置（全量替换）

        先删除数据库中不在列表中的 Agent，再逐一 upsert。
        """
        new_names = {a["name"] for a in agents_data}
        existing = self.get_all_agents()
        for ex in existing:
            if ex["name"] not in new_names:
                self.delete_agent(ex["name"])
        for agent_data in agents_data:
            self.save_agent(agent_data)

    # ================================================================== #
    #  项目存档（导出/导入）
    # ================================================================== #

    def export_project_archive(self, project_id: str) -> dict[str, Any]:
        """
        将项目所有数据导出为可序列化的字典

        包含：项目元数据、对话历史、项目记忆、决策日志

        参数:
            project_id: 项目 ID

        返回:
            包含所有项目数据的字典
        """
        archive: dict[str, Any] = {
            "magic_music_archive": True,
            "version": "0.0.1",
        }

        # 项目元数据
        project = self.get_project(project_id)
        if project:
            # 解析 JSON 字段
            for key in ("mood", "references_", "music_params", "confirmed"):
                if key in project and isinstance(project[key], str):
                    project[key] = self.parse_json(project[key], project[key])
            archive["project"] = project

        # 对话历史
        chat_rows = self.query(
            "chat_history",
            {"project_id": project_id},
            order_by="created_at ASC",
        )
        archive["chat_history"] = [dict(r) for r in chat_rows]

        # 项目记忆
        mem_rows = self.query("memory_project", {"project_id": project_id})
        archive["memory_project"] = [dict(r) for r in mem_rows]

        # Agent 记忆
        agent_mem_rows = self.query("memory_agent", {"project_id": project_id})
        archive["memory_agent"] = [dict(r) for r in agent_mem_rows]

        # 决策日志
        log_rows = self.query(
            "decision_log",
            {"project_id": project_id},
            order_by="created_at ASC",
        )
        archive["decision_log"] = [dict(r) for r in log_rows]

        return archive

    def import_project_archive(self, archive: dict[str, Any]) -> str:
        """
        从存档字典导入项目数据

        参数:
            archive: export_project_archive 输出的字典

        返回:
            导入的项目 ID
        """
        project_data = archive.get("project")
        if not project_data:
            raise ValueError("存档文件中缺少项目数据")

        project_id = project_data.get("project_id", "")
        if not project_id:
            raise ValueError("存档文件中缺少 project_id")

        # 检查是否已存在同 ID 项目
        existing = self.get_project(project_id)
        if existing:
            # 先清除旧数据
            self.delete_project(project_id)

        # 导入项目元数据
        insert_data = {}
        for key in (
            "project_id",
            "title",
            "theme",
            "mood",
            "references_",
            "music_params",
            "confirmed",
            "status",
            "created_at",
            "updated_at",
        ):
            if key in project_data:
                insert_data[key] = project_data[key]
        self.insert("projects", insert_data)

        # 导入对话历史
        for msg in archive.get("chat_history", []):
            self.insert(
                "chat_history",
                {
                    "session_id": msg.get("session_id", "default"),
                    "project_id": project_id,
                    "role": msg.get("role", "assistant"),
                    "agent_name": msg.get("agent_name", ""),
                    "content": msg.get("content", ""),
                    "created_at": msg.get("created_at", ""),
                },
            )

        # 导入项目记忆
        for mem in archive.get("memory_project", []):
            self.insert(
                "memory_project",
                {
                    "project_id": project_id,
                    "key": mem.get("key", ""),
                    "value": mem.get("value", ""),
                    "data_type": mem.get("data_type", "confirmed"),
                    "updated_by": mem.get("updated_by", "system"),
                },
            )

        # 导入 Agent 记忆
        for mem in archive.get("memory_agent", []):
            self.insert(
                "memory_agent",
                {
                    "agent_name": mem.get("agent_name", ""),
                    "project_id": project_id,
                    "key": mem.get("key", ""),
                    "value": mem.get("value", ""),
                    "data_type": mem.get("data_type", "draft"),
                },
            )

        # 导入决策日志
        for log in archive.get("decision_log", []):
            self.insert(
                "decision_log",
                {
                    "project_id": project_id,
                    "agent_name": log.get("agent_name", ""),
                    "decision": log.get("decision", ""),
                    "reason": log.get("reason", ""),
                    "status": log.get("status", "pending"),
                    "impact": log.get("impact", ""),
                },
            )

        return project_id

    # ================================================================== #
    #  JSON 辅助
    # ================================================================== #

    @staticmethod
    def parse_json(value: Any, default: Any = None) -> Any:
        """
        安全解析 JSON 字符串

        参数:
            value:   可能是 JSON 字符串的值
            default: 解析失败时的默认值

        返回:
            解析后的 Python 对象，或 default
        """
        if value is None:
            return default
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return default if default is not None else value

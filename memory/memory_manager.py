# -*- coding: utf-8 -*-
"""
记忆体总管理器

统一管理四层记忆的读写操作：
- 第1层：用户全局记忆（长期持久化）
- 第2层：项目级共享记忆（项目存续期间）
- 第3层：Agent 私有工作记忆（跨项目累积）
- 第4层：会话级短期记忆（当前对话轮次）
+ 决策日志（永久保留）
"""

import json
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class MemoryManager:
    """
    记忆体统一管理器

    职责：
    - 统一调度四层记忆的读写
    - 实现"提炼后写入"机制（不直接塞对话原文）
    - 按角色按需召回记忆
    - 管理记忆数据的分类（已确认事实/工作假设/草稿素材）
    """

    def __init__(self, db_manager=None):
        """
        初始化记忆管理器

        参数:
            db_manager: 数据库管理器
        """
        self.db = db_manager

    # ================================================================== #
    #  第1层：用户全局记忆
    # ================================================================== #

    def get_global(self, key: str, default: Any = None) -> Any:
        """读取全局记忆"""
        if not self.db:
            return default
        rows = self.db.query("memory_global", {"key": key}, limit=1)
        if rows:
            return self.db.parse_json(rows[0]["value"], rows[0]["value"])
        return default

    def set_global(self, key: str, value: Any, updated_by: str = "system",
                   data_type: str = "confirmed"):
        """写入全局记忆"""
        if not self.db:
            return
        val = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)
        self.db.upsert("memory_global", {
            "key": key,
            "value": val,
            "data_type": data_type,
            "updated_by": updated_by,
        }, conflict_columns=["key"])

    def get_user_profile(self) -> dict:
        """获取用户画像"""
        return self.get_global("user_profile", {
            "preferred_genres": [],
            "lyric_preferences": [],
            "arrangement_preferences": [],
            "communication_style": "直接",
            "taboos": [],
        })

    # ================================================================== #
    #  第2层：项目级记忆
    # ================================================================== #

    def get_project_memory(self, project_id: str, key: str, default: Any = None) -> Any:
        """读取项目记忆"""
        if not self.db:
            return default
        rows = self.db.query("memory_project", {
            "project_id": project_id, "key": key
        }, limit=1)
        if rows:
            return self.db.parse_json(rows[0]["value"], rows[0]["value"])
        return default

    def set_project_memory(self, project_id: str, key: str, value: Any,
                           updated_by: str = "system", data_type: str = "confirmed"):
        """写入项目记忆"""
        if not self.db:
            return
        val = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)
        self.db.upsert("memory_project", {
            "project_id": project_id,
            "key": key,
            "value": val,
            "data_type": data_type,
            "updated_by": updated_by,
        }, conflict_columns=["project_id", "key"])

    # ================================================================== #
    #  第3层：Agent 私有记忆
    # ================================================================== #

    def get_agent_memory(self, agent_name: str, project_id: str,
                         key: str, default: Any = None) -> Any:
        """读取 Agent 私有记忆"""
        if not self.db:
            return default
        rows = self.db.query("memory_agent", {
            "agent_name": agent_name, "project_id": project_id, "key": key
        }, limit=1)
        if rows:
            return self.db.parse_json(rows[0]["value"], rows[0]["value"])
        return default

    def set_agent_memory(self, agent_name: str, project_id: str,
                         key: str, value: Any, data_type: str = "draft"):
        """写入 Agent 私有记忆"""
        if not self.db:
            return
        val = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)
        self.db.upsert("memory_agent", {
            "agent_name": agent_name,
            "project_id": project_id,
            "key": key,
            "value": val,
            "data_type": data_type,
        }, conflict_columns=["agent_name", "project_id", "key"])

    # ================================================================== #
    #  第4层：会话级记忆
    # ================================================================== #

    def get_session(self, session_id: str, key: str, default: Any = None) -> Any:
        """读取会话记忆"""
        if not self.db:
            return default
        rows = self.db.query("memory_session", {
            "session_id": session_id, "key": key
        }, limit=1)
        if rows:
            return self.db.parse_json(rows[0]["value"], rows[0]["value"])
        return default

    def set_session(self, session_id: str, key: str, value: Any):
        """写入会话记忆"""
        if not self.db:
            return
        val = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)
        self.db.upsert("memory_session", {
            "session_id": session_id,
            "key": key,
            "value": val,
        }, conflict_columns=["session_id", "key"])

    # ================================================================== #
    #  决策日志
    # ================================================================== #

    def add_decision(self, project_id: str, agent_name: str,
                     decision: str, reason: str = "",
                     status: str = "pending", impact: str = ""):
        """添加决策日志"""
        if not self.db:
            return
        self.db.insert("decision_log", {
            "project_id": project_id,
            "agent_name": agent_name,
            "decision": decision,
            "reason": reason,
            "status": status,
            "impact": impact,
        })

    def get_decisions(self, project_id: str, limit: int = 20) -> list[dict]:
        """获取项目的决策日志"""
        if not self.db:
            return []
        return self.db.query(
            "decision_log",
            {"project_id": project_id},
            order_by="created_at DESC",
            limit=limit,
        )

    # ================================================================== #
    #  按角色召回记忆
    # ================================================================== #

    def recall_for_agent(self, agent_name: str, project_id: str) -> dict:
        """
        按角色召回相关记忆

        参数:
            agent_name: Agent 名称
            project_id: 项目 ID

        返回:
            召回的记忆字典
        """
        recall = {
            "user_profile": self.get_user_profile(),
        }

        if agent_name == "Magic":
            recall["recent_decisions"] = self.get_decisions(project_id, limit=5)
        elif agent_name == "Word":
            recall["keywords"] = self.get_project_memory(project_id, "keywords", [])
            recall["confirmed_lyrics"] = self.get_project_memory(project_id, "confirmed_lyrics", "")
        elif agent_name == "Kiki":
            recall["confirmed_lyrics"] = self.get_project_memory(project_id, "confirmed_lyrics", "")
            recall["music_structure"] = self.get_project_memory(project_id, "structure", "")
        elif agent_name == "Cat":
            recall["style_tags"] = self.get_project_memory(project_id, "style_tags", [])
            recall["emotion_map"] = self.get_project_memory(project_id, "emotion_map", {})

        return recall

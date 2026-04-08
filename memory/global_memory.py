# -*- coding: utf-8 -*-
"""
用户全局记忆模块（第 1 层）

管理用户的长期偏好和习惯信息。

特性：
- 生命周期：长期持久化
- 读权限：所有 Agent 可读
- 写权限：仅 Magic 或系统管理器可写主字段，其他 Agent 可写建议
- 存储内容：用户身份偏好、常用音乐风格、语气偏好、禁忌项、长期目标

数据分类：
- confirmed  已确认事实（高可信）：用户明确确认的内容
- hypothesis 工作假设（可变）：推测性判断、未确认建议
- draft      草稿素材（临时）：备选方案、搜索结果
"""

import json
import logging
from typing import Any, Optional

from db.database import DatabaseManager

logger = logging.getLogger(__name__)

# 有权限直接写入全局记忆主字段的 Agent 名单
_WRITE_AUTHORIZED_AGENTS = frozenset({"Magic", "system"})

# 用户画像的默认结构
_DEFAULT_USER_PROFILE: dict[str, Any] = {
    "preferred_genres": [],        # 偏好音乐风格，如 ["流行", "民谣"]
    "lyric_preferences": [],       # 歌词偏好，如 ["有画面感", "避免堆砌辞藻"]
    "arrangement_preferences": [], # 编曲偏好，如 ["不要太满", "保留空间感"]
    "communication_style": "直接", # 沟通风格
    "taboos": [],                  # 禁忌项
    "audience": "",                # 目标听众
}


class GlobalMemory:
    """
    用户全局记忆管理

    提供对第 1 层记忆（memory_global 表）的读写操作。
    确保写入权限控制和数据分类存储。
    """

    def __init__(self, db: DatabaseManager) -> None:
        """
        初始化全局记忆

        参数:
            db: 数据库管理器实例
        """
        self._db = db
        logger.info("用户全局记忆初始化完成")

    # ================================================================== #
    #  读取操作（所有 Agent 可用）
    # ================================================================== #

    def get(self, key: str, default: Any = None) -> Any:
        """
        读取指定键的全局记忆

        参数:
            key:     记忆键名（如 "preferred_genres"）
            default: 键不存在时的默认值

        返回:
            记忆值（自动反序列化 JSON），或 default
        """
        rows = self._db.query(
            table="memory_global",
            conditions={"key": key},
            limit=1,
        )
        if not rows:
            return default

        return self._db.parse_json(rows[0]["value"], default=default)

    def get_user_profile(self) -> dict[str, Any]:
        """
        获取完整的用户画像

        返回一个包含所有偏好字段的字典。
        缺失的字段会使用默认值填充。

        返回:
            用户画像字典
        """
        stored = self.get("user_profile", default={})
        # 用默认值填充缺失字段，不修改已有值
        profile = dict(_DEFAULT_USER_PROFILE)
        if isinstance(stored, dict):
            profile.update(stored)
        return profile

    def get_all(
        self,
        data_type: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """
        获取所有全局记忆条目

        参数:
            data_type: 可选的数据分类过滤（confirmed / hypothesis / draft）

        返回:
            记忆条目列表，每个条目包含 key, value, data_type, updated_by 等
        """
        conditions: dict[str, Any] = {}
        if data_type is not None:
            conditions["data_type"] = data_type

        rows = self._db.query(
            table="memory_global",
            conditions=conditions if conditions else None,
            order_by="updated_at DESC",
        )
        # 反序列化所有 value 字段
        result = []
        for row in rows:
            entry = dict(row)
            entry["value"] = self._db.parse_json(entry["value"], default=entry["value"])
            result.append(entry)
        return result

    def get_by_keys(self, keys: list[str]) -> dict[str, Any]:
        """
        批量读取多个键的记忆值

        参数:
            keys: 需要读取的键名列表

        返回:
            键名 -> 值 的字典（不存在的键不会出现在结果中）
        """
        if not keys:
            return {}

        placeholders = ", ".join(["?"] * len(keys))
        sql = f"SELECT key, value FROM memory_global WHERE key IN ({placeholders})"
        rows = self._db.query_sql(sql, keys)

        return {
            row["key"]: self._db.parse_json(row["value"], default=row["value"])
            for row in rows
        }

    # ================================================================== #
    #  写入操作（受权限控制）
    # ================================================================== #

    def set(
        self,
        key: str,
        value: Any,
        *,
        data_type: str = "confirmed",
        updated_by: str = "system",
    ) -> bool:
        """
        写入或更新全局记忆

        仅 Magic 和 system 可以直接写入主字段。
        其他 Agent 只能写入 hypothesis 或 draft 类型的建议。

        参数:
            key:        记忆键名
            value:      记忆值（dict/list 会自动序列化为 JSON）
            data_type:  数据分类（confirmed / hypothesis / draft）
            updated_by: 写入者名称

        返回:
            是否写入成功
        """
        # 权限检查：非授权 Agent 不能直接写入 confirmed 类型
        if (
            updated_by not in _WRITE_AUTHORIZED_AGENTS
            and data_type == "confirmed"
        ):
            logger.warning(
                "Agent '%s' 无权写入 confirmed 类型的全局记忆，"
                "已自动降级为 hypothesis",
                updated_by,
            )
            data_type = "hypothesis"

        self._db.upsert(
            table="memory_global",
            data={
                "key": key,
                "value": value,
                "data_type": data_type,
                "updated_by": updated_by,
                "updated_at": "datetime('now', 'localtime')",
            },
            conflict_columns=["key"],
        )
        logger.info(
            "全局记忆已更新: key='%s', type='%s', by='%s'",
            key, data_type, updated_by,
        )
        return True

    def update_user_profile(
        self,
        updates: dict[str, Any],
        *,
        updated_by: str = "system",
    ) -> dict[str, Any]:
        """
        部分更新用户画像

        仅更新指定的字段，不影响其他字段。
        返回更新后的完整画像。

        参数:
            updates:    需要更新的字段字典
            updated_by: 更新者名称

        返回:
            更新后的完整用户画像
        """
        # 读取现有画像
        current = self.get_user_profile()

        # 合并更新（创建新字典，不修改原有对象）
        updated = dict(current)
        updated.update(updates)

        # 写入
        self.set(
            key="user_profile",
            value=updated,
            data_type="confirmed",
            updated_by=updated_by,
        )

        logger.info("用户画像已更新字段: %s", list(updates.keys()))
        return updated

    def suggest(
        self,
        key: str,
        value: Any,
        *,
        suggested_by: str,
    ) -> bool:
        """
        Agent 提交记忆建议（不直接写入主记忆）

        建议以 hypothesis 类型存储，等待 Magic 或用户确认后
        才会提升为 confirmed。

        参数:
            key:          建议的记忆键名（会加上 suggestion_ 前缀）
            value:        建议的值
            suggested_by: 建议提出者

        返回:
            是否提交成功
        """
        suggestion_key = f"suggestion_{suggested_by}_{key}"
        return self.set(
            key=suggestion_key,
            value=value,
            data_type="hypothesis",
            updated_by=suggested_by,
        )

    def confirm_suggestion(
        self,
        suggestion_key: str,
        target_key: str,
    ) -> bool:
        """
        确认一条建议，将其提升为正式记忆

        参数:
            suggestion_key: 建议的键名（带 suggestion_ 前缀的）
            target_key:     目标正式键名

        返回:
            是否确认成功
        """
        suggestion_value = self.get(suggestion_key)
        if suggestion_value is None:
            logger.warning("建议 '%s' 不存在，无法确认", suggestion_key)
            return False

        # 写入正式记忆
        self.set(
            key=target_key,
            value=suggestion_value,
            data_type="confirmed",
            updated_by="Magic",
        )

        # 删除建议条目
        self._db.delete(
            table="memory_global",
            conditions={"key": suggestion_key},
        )
        logger.info("建议 '%s' 已确认并写入 '%s'", suggestion_key, target_key)
        return True

    # ================================================================== #
    #  删除操作
    # ================================================================== #

    def delete(self, key: str) -> bool:
        """
        删除指定键的全局记忆

        参数:
            key: 记忆键名

        返回:
            是否删除成功（True = 找到并删除了记录）
        """
        count = self._db.delete(
            table="memory_global",
            conditions={"key": key},
        )
        if count > 0:
            logger.info("全局记忆已删除: key='%s'", key)
            return True

        logger.debug("全局记忆删除失败，键 '%s' 不存在", key)
        return False

    def clear_suggestions(self, suggested_by: Optional[str] = None) -> int:
        """
        清除建议条目

        参数:
            suggested_by: 仅清除指定 Agent 的建议；为 None 则清除所有建议

        返回:
            删除的条目数
        """
        if suggested_by:
            # 使用自定义 SQL 匹配前缀
            sql = (
                "DELETE FROM memory_global "
                "WHERE key LIKE ? AND data_type = 'hypothesis'"
            )
            rows = self._db.query_sql(
                "SELECT COUNT(*) as cnt FROM memory_global "
                "WHERE key LIKE ? AND data_type = 'hypothesis'",
                [f"suggestion_{suggested_by}_%"],
            )
            count = rows[0]["cnt"] if rows else 0
            if count > 0:
                with self._db.get_connection() as conn:
                    conn.execute(sql, [f"suggestion_{suggested_by}_%"])
            return count

        # 清除所有 hypothesis 类型
        return self._db.delete(
            table="memory_global",
            conditions={"data_type": "hypothesis"},
        )

# -*- coding: utf-8 -*-
"""
Skill 注册与管理模块

SkillRegistry 是 Skill 系统的核心管理器，负责：
- 注册和注销 Skill 实例
- 按名称查找 Skill
- 按 Agent 筛选可用 Skill
- 维护全局 Skill 注册表

所有 Skill 实例必须通过 SkillRegistry 注册后才能被 Agent 调用。
"""

from __future__ import annotations

import logging
from typing import Any

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)


class SkillRegistry:
    """
    Skill 注册表

    集中管理所有已注册的 Skill 实例，提供查询和过滤功能。
    采用字典存储，以 skill.name 作为唯一键。

    使用方式:
        registry = SkillRegistry()
        registry.register(SearchWebSkill())
        skill = registry.get("search_web")
        agent_skills = registry.list_by_agent("Magic")
    """

    def __init__(self) -> None:
        """初始化空的注册表"""
        # 使用字典存储，键为 skill 名称，值为 BaseSkill 实例
        self._skills: dict[str, BaseSkill] = {}

    def register(self, skill: BaseSkill) -> None:
        """
        注册一个 Skill 到注册表

        如果同名 Skill 已存在，将覆盖旧的注册并记录警告日志。

        Args:
            skill: 要注册的 Skill 实例，必须是 BaseSkill 的子类

        Raises:
            TypeError: 传入的对象不是 BaseSkill 的子类时抛出
            ValueError: Skill 名称为空时抛出
        """
        if not isinstance(skill, BaseSkill):
            raise TypeError(
                f"只能注册 BaseSkill 的子类，收到: {type(skill).__name__}"
            )

        if not skill.name:
            raise ValueError("Skill 名称不能为空")

        if skill.name in self._skills:
            logger.warning(
                "Skill '%s' 已存在，将被覆盖", skill.name
            )

        self._skills[skill.name] = skill
        logger.info(
            "已注册 Skill: '%s' (分配给: %s)",
            skill.name,
            skill.assigned_agents,
        )

    def unregister(self, name: str) -> bool:
        """
        从注册表中移除指定 Skill

        Args:
            name: 要移除的 Skill 名称

        Returns:
            移除成功返回 True，Skill 不存在返回 False
        """
        if name in self._skills:
            del self._skills[name]
            logger.info("已注销 Skill: '%s'", name)
            return True

        logger.warning("尝试注销不存在的 Skill: '%s'", name)
        return False

    def get(self, name: str) -> BaseSkill | None:
        """
        按名称获取 Skill 实例

        Args:
            name: Skill 名称

        Returns:
            找到时返回 BaseSkill 实例，未找到返回 None
        """
        skill = self._skills.get(name)
        if skill is None:
            logger.debug("未找到 Skill: '%s'", name)
        return skill

    def list_all(self) -> list[BaseSkill]:
        """
        获取所有已注册的 Skill 列表

        Returns:
            所有已注册 Skill 的列表（包含已启用和已关闭的）
        """
        return list(self._skills.values())

    def list_enabled(self) -> list[BaseSkill]:
        """
        获取所有已启用的 Skill 列表

        Returns:
            仅包含 enabled=True 的 Skill 列表
        """
        return [
            skill for skill in self._skills.values()
            if skill.enabled
        ]

    def list_by_agent(self, agent_name: str) -> list[BaseSkill]:
        """
        获取分配给指定 Agent 的所有 Skill

        仅返回已启用且分配给该 Agent 的 Skill。

        Args:
            agent_name: Agent 名称（如 'Magic', 'Word', 'Kiki', 'Cat'）

        Returns:
            该 Agent 可使用的 Skill 列表
        """
        return [
            skill for skill in self._skills.values()
            if skill.enabled and agent_name in skill.assigned_agents
        ]

    def to_dict_list(self) -> list[dict[str, Any]]:
        """
        将所有 Skill 信息序列化为字典列表

        用于保存配置或传递给前端管理界面。

        Returns:
            每个 Skill 的元信息字典组成的列表
        """
        return [skill.to_dict() for skill in self._skills.values()]

    @property
    def count(self) -> int:
        """已注册 Skill 的数量"""
        return len(self._skills)

    def __contains__(self, name: str) -> bool:
        """支持 'name in registry' 语法检查 Skill 是否已注册"""
        return name in self._skills

    def __repr__(self) -> str:
        enabled = sum(1 for s in self._skills.values() if s.enabled)
        return (
            f"<SkillRegistry 共 {self.count} 个技能, "
            f"已启用 {enabled} 个>"
        )

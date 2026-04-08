# -*- coding: utf-8 -*-
"""
Skill 基类模块

定义所有 Skill 的统一接口和基础属性。
每个 Skill 必须继承 BaseSkill 并实现 execute 方法。

Skill 是 Agent 可调用的独立功能单元，具备：
- 明确的输入输出 schema
- 可配置的依赖项
- 可分配给特定 Agent
- 可通过后台管理界面启用/关闭
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class BaseSkill(ABC):
    """
    Skill 基类

    所有 Skill 继承此类，统一管理技能的元信息和执行接口。

    Attributes:
        name: 技能名称，全局唯一标识（如 'search_web'）
        description: 技能功能描述，用于 Agent 理解该技能的用途
        input_schema: 输入参数定义（JSON Schema 格式的字典）
        output_schema: 输出格式定义（JSON Schema 格式的字典）
        dependencies: 依赖的第三方包列表（如 ['requests', 'trafilatura']）
        enabled: 是否启用，关闭后 Agent 无法调用此技能
        assigned_agents: 分配给哪些 Agent（Agent 名称列表）
    """

    name: str = ""
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    dependencies: list[str] = field(default_factory=list)
    enabled: bool = True
    assigned_agents: list[str] = field(default_factory=list)

    @abstractmethod
    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        执行技能的核心方法

        每个具体 Skill 必须实现此方法，根据输入数据执行相应操作并返回结果。

        Args:
            input_data: 符合 input_schema 定义的输入参数字典

        Returns:
            符合 output_schema 定义的输出结果字典

        Raises:
            ValueError: 输入数据不符合 schema 要求时抛出
            RuntimeError: 技能执行过程中发生不可恢复错误时抛出
        """
        ...

    def validate_input(self, input_data: dict[str, Any]) -> bool:
        """
        验证输入数据是否符合 input_schema 定义

        基础实现检查必填字段是否存在。
        子类可覆盖此方法以添加更严格的验证逻辑。

        Args:
            input_data: 待验证的输入数据

        Returns:
            验证通过返回 True

        Raises:
            ValueError: 缺少必填字段或字段类型不匹配时抛出
        """
        # 检查 schema 中标记为 required 的字段
        required_fields = self.input_schema.get("required", [])
        properties = self.input_schema.get("properties", {})

        for field_name in required_fields:
            if field_name not in input_data:
                raise ValueError(
                    f"技能 '{self.name}' 缺少必填输入字段: '{field_name}'"
                )

        # 检查提供的字段是否在 schema 定义中
        for key in input_data:
            if properties and key not in properties:
                logger.warning(
                    "技能 '%s' 收到未定义的输入字段: '%s'，将忽略",
                    self.name,
                    key,
                )

        return True

    def is_available(self) -> bool:
        """
        检查技能是否可用

        综合判断技能的启用状态和依赖是否满足。

        Returns:
            技能可用返回 True，否则返回 False
        """
        if not self.enabled:
            logger.info("技能 '%s' 当前已关闭", self.name)
            return False

        # 检查依赖包是否已安装
        for dep in self.dependencies:
            try:
                __import__(dep)
            except ImportError:
                logger.warning(
                    "技能 '%s' 的依赖 '%s' 未安装，技能不可用",
                    self.name,
                    dep,
                )
                return False

        return True

    def to_dict(self) -> dict[str, Any]:
        """
        将技能信息序列化为字典

        用于保存到数据库或传递给前端管理界面。

        Returns:
            包含技能所有元信息的字典
        """
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "dependencies": list(self.dependencies),
            "enabled": self.enabled,
            "assigned_agents": list(self.assigned_agents),
        }

    def __repr__(self) -> str:
        status = "启用" if self.enabled else "关闭"
        return (
            f"<Skill '{self.name}' [{status}] "
            f"分配给: {self.assigned_agents}>"
        )

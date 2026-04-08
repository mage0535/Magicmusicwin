# -*- coding: utf-8 -*-
"""决策日志 - 永久保留，所有 Agent 可读可追加"""

from memory.memory_manager import MemoryManager


class DecisionLog:
    """决策日志的便捷封装"""

    def __init__(self, memory_manager: MemoryManager, project_id: str):
        self.mm = memory_manager
        self.project_id = project_id

    def add(self, agent_name: str, decision: str, reason: str = "",
            status: str = "pending", impact: str = ""):
        self.mm.add_decision(self.project_id, agent_name, decision, reason, status, impact)

    def get_recent(self, limit: int = 20) -> list[dict]:
        return self.mm.get_decisions(self.project_id, limit)

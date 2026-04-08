# -*- coding: utf-8 -*-
"""Agent 私有工作记忆 - 仅 Agent 本身可读写"""

from memory.memory_manager import MemoryManager


class AgentMemory:
    """Agent 私有记忆的便捷封装"""

    def __init__(self, memory_manager: MemoryManager, agent_name: str, project_id: str):
        self.mm = memory_manager
        self.agent_name = agent_name
        self.project_id = project_id

    def get(self, key: str, default=None):
        return self.mm.get_agent_memory(self.agent_name, self.project_id, key, default)

    def set(self, key: str, value, data_type: str = "draft"):
        self.mm.set_agent_memory(self.agent_name, self.project_id, key, value, data_type)

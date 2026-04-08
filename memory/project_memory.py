# -*- coding: utf-8 -*-
"""项目级共享记忆 - 项目存续期间有效，所有 Agent 可读"""

from memory.memory_manager import MemoryManager


class ProjectMemory:
    """项目级记忆的便捷封装"""

    def __init__(self, memory_manager: MemoryManager, project_id: str):
        self.mm = memory_manager
        self.project_id = project_id

    def get(self, key: str, default=None):
        return self.mm.get_project_memory(self.project_id, key, default)

    def set(self, key: str, value, updated_by: str = "system"):
        self.mm.set_project_memory(self.project_id, key, value, updated_by)

# -*- coding: utf-8 -*-
"""会话级短期记忆 - 当前对话轮次有效"""

from memory.memory_manager import MemoryManager


class SessionMemory:
    """会话级记忆的便捷封装"""

    def __init__(self, memory_manager: MemoryManager, session_id: str):
        self.mm = memory_manager
        self.session_id = session_id

    def get(self, key: str, default=None):
        return self.mm.get_session(self.session_id, key, default)

    def set(self, key: str, value):
        self.mm.set_session(self.session_id, key, value)

# -*- coding: utf-8 -*-
"""
db 包初始化模块

数据库层，负责 SQLite 数据库的管理、数据模型定义和 CRUD 操作。
"""

from db.database import DatabaseManager

__all__ = ["DatabaseManager"]

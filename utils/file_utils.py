# -*- coding: utf-8 -*-
"""
文件工具模块

提供文件操作的通用工具函数
"""

import logging
import re
import unicodedata
from pathlib import Path

logger = logging.getLogger(__name__)

# 项目输出目录
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "outputs"


def ensure_dir(path: str | Path) -> Path:
    """
    确保目录存在，不存在则创建

    参数:
        path: 目录路径

    返回:
        Path 对象
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def safe_filename(name: str, max_length: int = 100) -> str:
    """
    将字符串转换为安全的文件名

    参数:
        name: 原始文件名
        max_length: 最大长度

    返回:
        安全的文件名字符串
    """
    # 移除不安全字符，保留中文、字母、数字、下划线和连字符
    safe = re.sub(r'[<>:"/\\|?*]', '_', name)
    # 去除首尾空格和点
    safe = safe.strip('. ')
    # 截断到最大长度
    if len(safe) > max_length:
        safe = safe[:max_length]
    # 如果结果为空，使用默认名
    return safe or "untitled"


def get_output_path(project_name: str, file_type: str) -> Path:
    """
    获取项目输出文件路径

    参数:
        project_name: 项目名称
        file_type: 文件类型后缀（如 'txt', 'pdf', 'wav'）

    返回:
        输出文件的完整路径
    """
    ensure_dir(OUTPUT_DIR)
    filename = f"{safe_filename(project_name)}.{file_type}"
    return OUTPUT_DIR / filename

# -*- coding: utf-8 -*-
"""
Word 文档阅读技能模块

使用 python-docx 读取 .docx 格式的 Word 文档内容。
提取文档中的段落文本、标题和元数据信息。

主要用途：
- 读取用户提供的歌词文档、创作素材等 Word 文件
- 通用技能，可分配给任意 Agent

分配给: 通用（所有 Agent 均可使用）
"""

from __future__ import annotations

import logging
import os
from typing import Any

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)


class ReadDocxSkill(BaseSkill):
    """
    Word 文档阅读技能

    读取 .docx 格式的 Word 文档，提取段落文本、标题结构和文档元数据。
    """

    def __init__(self) -> None:
        """初始化 Word 文档阅读技能"""
        super().__init__(
            name="read_docx",
            description="读取 Word (.docx) 文档的段落内容、标题和元数据",
            input_schema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": ".docx 文件的绝对路径",
                    },
                },
                "required": ["file_path"],
            },
            output_schema={
                "type": "object",
                "properties": {
                    "paragraphs": {
                        "type": "array",
                        "description": "所有段落的文本内容列表",
                        "items": {"type": "string"},
                    },
                    "headings": {
                        "type": "array",
                        "description": "文档中的标题列表",
                        "items": {
                            "type": "object",
                            "properties": {
                                "level": {"type": "integer"},
                                "text": {"type": "string"},
                            },
                        },
                    },
                    "metadata": {
                        "type": "object",
                        "description": "文档元数据",
                    },
                },
            },
            dependencies=["docx"],
            enabled=True,
            # 通用技能，分配给所有 Agent
            assigned_agents=["Magic", "Word", "Kiki", "Cat"],
        )

    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        执行 Word 文档读取

        打开 .docx 文件，遍历所有段落提取文本和标题，
        同时读取文档的核心属性作为元数据。

        Args:
            input_data: 包含文件路径的字典
                - file_path (str): .docx 文件绝对路径（必填）

        Returns:
            读取结果字典:
                - paragraphs: 所有正文段落的文本列表
                - headings: 标题列表（含级别和文本）
                - metadata: 文档元数据（标题、作者、创建日期等）
        """
        self.validate_input(input_data)

        file_path = input_data["file_path"]

        # 检查文件是否存在
        if not os.path.isfile(file_path):
            logger.error("Word 文件不存在: %s", file_path)
            return {
                "paragraphs": [],
                "headings": [],
                "metadata": {},
                "error": f"文件不存在: {file_path}",
            }

        # 检查文件扩展名
        if not file_path.lower().endswith(".docx"):
            logger.warning("文件可能不是 .docx 格式: %s", file_path)

        logger.info("开始读取 Word 文档: %s", file_path)

        try:
            from docx import Document

            doc = Document(file_path)

            # 提取段落和标题
            paragraphs: list[str] = []
            headings: list[dict[str, Any]] = []

            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if not text:
                    continue  # 跳过空段落

                # 检查是否为标题样式（Heading 1-9）
                style_name = paragraph.style.name if paragraph.style else ""
                if style_name.startswith("Heading"):
                    # 提取标题级别（Heading 1 -> level 1）
                    try:
                        level = int(style_name.replace("Heading", "").strip())
                    except ValueError:
                        level = 0
                    headings.append({
                        "level": level,
                        "text": text,
                    })
                else:
                    # 普通段落文本
                    paragraphs.append(text)

            # 提取文档元数据
            metadata = self._extract_metadata(doc)

            logger.info(
                "Word 文档读取完成: %d 个段落, %d 个标题",
                len(paragraphs), len(headings),
            )

            return {
                "paragraphs": paragraphs,
                "headings": headings,
                "metadata": metadata,
            }

        except ImportError:
            logger.error("python-docx 未安装")
            return {
                "paragraphs": [],
                "headings": [],
                "metadata": {},
                "error": "python-docx 未安装，请运行: pip install python-docx",
            }
        except Exception as exc:
            logger.error("读取 Word 文档失败: %s", exc)
            return {
                "paragraphs": [],
                "headings": [],
                "metadata": {},
                "error": f"读取 Word 文档失败: {exc}",
            }

    def _extract_metadata(self, doc: Any) -> dict[str, Any]:
        """
        提取 Word 文档的核心属性元数据

        Args:
            doc: python-docx Document 对象

        Returns:
            元数据字典，包含标题、作者、创建日期等
        """
        props = doc.core_properties
        return {
            "title": props.title or "",
            "author": props.author or "",
            "subject": props.subject or "",
            "created": str(props.created) if props.created else "",
            "modified": str(props.modified) if props.modified else "",
            "last_modified_by": props.last_modified_by or "",
            "revision": props.revision or 0,
            "paragraph_count": len(doc.paragraphs),
        }

# -*- coding: utf-8 -*-
"""
PDF 阅读技能模块

使用 PyMuPDF (fitz) 读取 PDF 文件的文本内容和元数据。
支持指定页码范围读取，适合读取参考乐谱、音乐理论资料等 PDF 文档。

主要用途：
- Kiki（做谱人）读取参考乐谱和音乐理论 PDF 文档

分配给: Kiki
"""

from __future__ import annotations

import logging
import os
from typing import Any

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)


class ReadPdfSkill(BaseSkill):
    """
    PDF 阅读技能

    读取 PDF 文件中的文本内容，支持按页码范围提取，
    同时返回 PDF 的元数据信息（作者、标题、页数等）。
    """

    def __init__(self) -> None:
        """初始化 PDF 阅读技能"""
        super().__init__(
            name="read_pdf",
            description="读取 PDF 文件的文本内容和元数据，支持指定页码范围",
            input_schema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "PDF 文件的绝对路径",
                    },
                    "page_range": {
                        "type": "string",
                        "description": (
                            "页码范围，格式示例: '1-5', '3', '1,3,5'。"
                            "不指定则读取全部页面"
                        ),
                        "default": "",
                    },
                },
                "required": ["file_path"],
            },
            output_schema={
                "type": "object",
                "properties": {
                    "pages": {
                        "type": "array",
                        "description": "每页的内容",
                        "items": {
                            "type": "object",
                            "properties": {
                                "page_num": {"type": "integer"},
                                "text": {"type": "string"},
                            },
                        },
                    },
                    "metadata": {
                        "type": "object",
                        "description": "PDF 元数据",
                    },
                },
            },
            dependencies=["fitz"],
            enabled=True,
            assigned_agents=["Kiki"],
        )

    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        执行 PDF 文件读取

        打开 PDF 文件，按指定页码范围提取文本，同时读取文件元数据。

        Args:
            input_data: 包含文件路径和页码范围的字典
                - file_path (str): PDF 文件绝对路径（必填）
                - page_range (str): 页码范围，可选

        Returns:
            读取结果字典:
                - pages: 每页内容列表，每项含 page_num 和 text
                - metadata: PDF 元数据（title, author, subject, page_count 等）
        """
        self.validate_input(input_data)

        file_path = input_data["file_path"]
        page_range = input_data.get("page_range", "")

        # 检查文件是否存在
        if not os.path.isfile(file_path):
            logger.error("PDF 文件不存在: %s", file_path)
            return {
                "pages": [],
                "metadata": {},
                "error": f"文件不存在: {file_path}",
            }

        logger.info(
            "开始读取 PDF: %s (页码范围: %s)",
            file_path, page_range or "全部",
        )

        try:
            import fitz  # PyMuPDF

            # 打开 PDF 文件
            doc = fitz.open(file_path)

            # 提取元数据
            metadata = self._extract_metadata(doc)

            # 解析页码范围，确定要读取哪些页
            page_indices = self._parse_page_range(
                page_range, doc.page_count
            )

            # 逐页提取文本内容
            pages = []
            for page_idx in page_indices:
                page = doc.load_page(page_idx)
                text = page.get_text("text")  # 提取纯文本
                pages.append({
                    "page_num": page_idx + 1,  # 页码从 1 开始展示
                    "text": text.strip(),
                })

            doc.close()

            logger.info(
                "PDF 读取完成: 共 %d 页, 提取了 %d 页",
                metadata.get("page_count", 0), len(pages),
            )

            return {
                "pages": pages,
                "metadata": metadata,
            }

        except ImportError:
            logger.error("PyMuPDF (fitz) 未安装")
            return {
                "pages": [],
                "metadata": {},
                "error": "PyMuPDF 未安装，请运行: pip install PyMuPDF",
            }
        except Exception as exc:
            logger.error("读取 PDF 失败: %s", exc)
            return {
                "pages": [],
                "metadata": {},
                "error": f"读取 PDF 失败: {exc}",
            }

    def _extract_metadata(self, doc: Any) -> dict[str, Any]:
        """
        提取 PDF 文件的元数据

        Args:
            doc: PyMuPDF Document 对象

        Returns:
            元数据字典，包含标题、作者、主题、页数等信息
        """
        raw_metadata = doc.metadata or {}
        return {
            "title": raw_metadata.get("title", ""),
            "author": raw_metadata.get("author", ""),
            "subject": raw_metadata.get("subject", ""),
            "creator": raw_metadata.get("creator", ""),
            "producer": raw_metadata.get("producer", ""),
            "page_count": doc.page_count,
            "format": raw_metadata.get("format", ""),
        }

    def _parse_page_range(
        self, page_range: str, total_pages: int
    ) -> list[int]:
        """
        解析页码范围字符串，返回零索引的页码列表

        支持以下格式：
        - 空字符串: 返回所有页码
        - "3": 单页（第3页 -> 索引2）
        - "1-5": 连续范围（第1-5页 -> 索引0-4）
        - "1,3,5": 逗号分隔的多个页码

        Args:
            page_range: 页码范围字符串（页码从1开始）
            total_pages: PDF 总页数

        Returns:
            零索引的页码列表
        """
        if not page_range.strip():
            # 未指定范围，返回所有页
            return list(range(total_pages))

        indices: list[int] = []
        parts = page_range.split(",")

        for part in parts:
            part = part.strip()
            if "-" in part:
                # 连续范围格式: "1-5"
                try:
                    start_str, end_str = part.split("-", 1)
                    start = max(1, int(start_str.strip()))
                    end = min(total_pages, int(end_str.strip()))
                    indices.extend(range(start - 1, end))
                except ValueError:
                    logger.warning("无法解析页码范围: '%s'", part)
            else:
                # 单个页码格式: "3"
                try:
                    page_num = int(part)
                    if 1 <= page_num <= total_pages:
                        indices.append(page_num - 1)
                    else:
                        logger.warning(
                            "页码 %d 超出范围 (1-%d)", page_num, total_pages
                        )
                except ValueError:
                    logger.warning("无法解析页码: '%s'", part)

        # 去重并排序
        return sorted(set(indices))

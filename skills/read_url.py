# -*- coding: utf-8 -*-
"""
网页正文提取技能模块

使用 trafilatura 库从网页 URL 中提取正文内容。
trafilatura 专为从网页中提取主体文本而设计，能自动过滤导航栏、广告等干扰内容。
当 trafilatura 无法提取时，使用 requests + BeautifulSoup 作为 fallback。

主要用途：
- Cat 提取参考编曲文章的正文内容
- 读取在线歌词、乐评等参考资料

分配给: Cat
"""

from __future__ import annotations

import logging
from typing import Any

import requests

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)


class ReadUrlSkill(BaseSkill):
    """
    网页正文提取技能

    从给定 URL 提取网页的标题、正文、作者和发布日期。
    优先使用 trafilatura，失败时 fallback 到 BeautifulSoup。
    """

    def __init__(self) -> None:
        """初始化网页正文提取技能"""
        super().__init__(
            name="read_url",
            description="从网页 URL 提取正文内容，支持自动去除广告和导航等干扰元素",
            input_schema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "要提取正文的网页 URL",
                    },
                },
                "required": ["url"],
            },
            output_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "网页标题"},
                    "text": {"type": "string", "description": "正文内容"},
                    "author": {"type": "string", "description": "作者"},
                    "date": {"type": "string", "description": "发布日期"},
                },
            },
            dependencies=["trafilatura", "requests", "bs4"],
            enabled=True,
            assigned_agents=["Cat"],
        )

    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        执行网页正文提取

        首先尝试使用 trafilatura 提取正文及元数据，
        如果失败则回退到 BeautifulSoup 进行基础提取。

        Args:
            input_data: 包含 URL 的字典
                - url (str): 目标网页地址（必填）

        Returns:
            提取结果字典:
                - title: 网页标题
                - text: 正文内容
                - author: 作者（可能为空）
                - date: 发布日期（可能为空）
        """
        self.validate_input(input_data)

        url = input_data["url"]
        logger.info("开始提取网页内容: %s", url)

        # 先下载网页 HTML 内容
        try:
            response = requests.get(
                url,
                timeout=20,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                },
            )
            response.raise_for_status()
            html_content = response.text
        except requests.RequestException as exc:
            logger.error("下载网页失败: %s - %s", url, exc)
            return {
                "title": "",
                "text": "",
                "author": "",
                "date": "",
                "error": f"下载网页失败: {exc}",
            }

        # 优先使用 trafilatura 提取
        result = self._extract_with_trafilatura(html_content, url)
        if result["text"]:
            return result

        # trafilatura 提取失败，fallback 到 BeautifulSoup
        logger.info("trafilatura 未提取到内容，尝试 BeautifulSoup fallback")
        return self._extract_with_beautifulsoup(html_content, url)

    def _extract_with_trafilatura(
        self, html: str, url: str
    ) -> dict[str, Any]:
        """
        使用 trafilatura 提取网页正文和元数据

        trafilatura 能自动识别正文区域，过滤导航、广告等噪音。
        同时提取标题、作者、发布日期等元数据。

        Args:
            html: 网页 HTML 原始内容
            url: 原始 URL（用于日志记录）

        Returns:
            包含 title/text/author/date 的结果字典
        """
        try:
            import trafilatura

            # 使用 trafilatura 提取正文
            text = trafilatura.extract(html)

            # 使用 trafilatura 提取元数据（标题、作者、日期等）
            metadata = trafilatura.extract_metadata(html)

            title = ""
            author = ""
            date = ""
            if metadata is not None:
                title = metadata.title or ""
                author = metadata.author or ""
                date = metadata.date or ""

            if text:
                logger.info(
                    "trafilatura 提取成功: 标题='%s', 正文长度=%d",
                    title, len(text),
                )

            return {
                "title": title,
                "text": text or "",
                "author": author,
                "date": date,
            }

        except Exception as exc:
            logger.warning("trafilatura 提取异常: %s", exc)
            return {
                "title": "",
                "text": "",
                "author": "",
                "date": "",
            }

    def _extract_with_beautifulsoup(
        self, html: str, url: str
    ) -> dict[str, Any]:
        """
        使用 BeautifulSoup 作为 fallback 提取网页内容

        当 trafilatura 无法提取时，使用 BeautifulSoup 进行基础的
        HTML 解析，提取标题和段落文本。

        Args:
            html: 网页 HTML 原始内容
            url: 原始 URL（用于日志记录）

        Returns:
            包含 title/text/author/date 的结果字典
        """
        try:
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(html, "html.parser")

            # 提取标题
            title = ""
            title_tag = soup.find("title")
            if title_tag:
                title = title_tag.get_text(strip=True)

            # 移除脚本和样式标签，避免干扰正文提取
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()

            # 提取所有段落文本
            paragraphs = soup.find_all("p")
            text = "\n".join(
                p.get_text(strip=True)
                for p in paragraphs
                if p.get_text(strip=True)
            )

            logger.info(
                "BeautifulSoup fallback 提取: 标题='%s', 正文长度=%d",
                title, len(text),
            )

            return {
                "title": title,
                "text": text,
                "author": "",
                "date": "",
            }

        except Exception as exc:
            logger.error("BeautifulSoup 提取失败: %s", exc)
            return {
                "title": "",
                "text": "",
                "author": "",
                "date": "",
                "error": f"网页正文提取失败: {exc}",
            }

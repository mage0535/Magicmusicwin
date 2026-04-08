# -*- coding: utf-8 -*-
"""
全网搜索技能模块

通过本地部署的 SearXNG 实例执行全网搜索，聚合多来源结果。
SearXNG 是一个隐私友好的元搜索引擎，可同时查询多个搜索引擎并去重。

主要用途：
- Magic 搜索用户提供的参考歌曲信息
- 搜索歌词灵感、音乐风格参考等创作素材

分配给: Magic
"""

from __future__ import annotations

import logging
from typing import Any

import requests

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)

# SearXNG 默认本地地址（通过 Docker 部署）
DEFAULT_SEARXNG_URL = "http://localhost:8080"


class SearchWebSkill(BaseSkill):
    """
    全网搜索技能

    通过 SearXNG 的 JSON API 执行搜索查询，返回结构化的搜索结果。
    支持指定语言、结果数量和时间范围筛选。
    """

    def __init__(self, searxng_url: str = DEFAULT_SEARXNG_URL) -> None:
        """
        初始化搜索技能

        Args:
            searxng_url: SearXNG 实例的 URL 地址，默认为本地 Docker 实例
        """
        super().__init__(
            name="search_web",
            description="全网搜索，通过 SearXNG 聚合多来源搜索结果",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词",
                    },
                    "language": {
                        "type": "string",
                        "description": "搜索语言代码（如 'zh-CN', 'en'）",
                        "default": "zh-CN",
                    },
                    "result_count": {
                        "type": "integer",
                        "description": "期望返回的结果数量",
                        "default": 10,
                    },
                    "time_range": {
                        "type": "string",
                        "description": "时间范围过滤（'day', 'week', 'month', 'year'）",
                        "default": "",
                    },
                },
                "required": ["query"],
            },
            output_schema={
                "type": "object",
                "properties": {
                    "results": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "url": {"type": "string"},
                                "snippet": {"type": "string"},
                                "source": {"type": "string"},
                            },
                        },
                    },
                    "total": {"type": "integer"},
                    "query": {"type": "string"},
                },
            },
            dependencies=["requests"],
            enabled=True,
            assigned_agents=["Magic"],
        )
        # SearXNG 实例地址
        self._searxng_url = searxng_url

    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        执行全网搜索

        向 SearXNG 发送搜索请求，解析并返回结构化结果。

        Args:
            input_data: 包含搜索参数的字典
                - query (str): 搜索关键词（必填）
                - language (str): 搜索语言，默认 'zh-CN'
                - result_count (int): 结果数量，默认 10
                - time_range (str): 时间范围，可选

        Returns:
            搜索结果字典，包含:
                - results: 搜索结果列表，每项含 title/url/snippet/source
                - total: 实际返回的结果数量
                - query: 原始搜索关键词
        """
        # 验证输入数据
        self.validate_input(input_data)

        query = input_data["query"]
        language = input_data.get("language", "zh-CN")
        result_count = input_data.get("result_count", 10)
        time_range = input_data.get("time_range", "")

        logger.info(
            "开始搜索: query='%s', language='%s', count=%d",
            query, language, result_count,
        )

        # 构建 SearXNG API 请求参数
        params: dict[str, Any] = {
            "q": query,
            "format": "json",           # 要求返回 JSON 格式
            "language": language,
            "number_of_results": result_count,
        }

        # 仅在指定时间范围时添加该参数
        if time_range:
            params["time_range"] = time_range

        try:
            # 向 SearXNG 发送搜索请求
            response = requests.get(
                f"{self._searxng_url}/search",
                params=params,
                timeout=15,
            )
            response.raise_for_status()

            data = response.json()

            # 解析搜索结果，提取标题、链接、摘要和来源
            results = []
            for item in data.get("results", [])[:result_count]:
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": item.get("content", ""),
                    "source": item.get("engine", "unknown"),
                })

            logger.info(
                "搜索完成，共获得 %d 条结果", len(results)
            )

            return {
                "results": results,
                "total": len(results),
                "query": query,
            }

        except requests.ConnectionError:
            # SearXNG 服务未启动或无法连接
            logger.error(
                "无法连接到 SearXNG 服务: %s", self._searxng_url
            )
            return {
                "results": [],
                "total": 0,
                "query": query,
                "error": (
                    f"无法连接到 SearXNG 服务 ({self._searxng_url})，"
                    "请检查 Docker 容器是否已启动"
                ),
            }
        except requests.Timeout:
            logger.error("SearXNG 搜索请求超时")
            return {
                "results": [],
                "total": 0,
                "query": query,
                "error": "搜索请求超时，请稍后重试",
            }
        except requests.RequestException as exc:
            logger.error("搜索请求失败: %s", exc)
            return {
                "results": [],
                "total": 0,
                "query": query,
                "error": f"搜索请求失败: {exc}",
            }

# -*- coding: utf-8 -*-
"""
SearXNG 搜索引擎管理模块

功能：
- 检测本地 Docker 部署的 SearXNG 实例
- 管理 SearXNG 连接配置
- 提供 fallback 到公共实例（仅用于测试）
"""

import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# 默认本地 SearXNG 地址
DEFAULT_LOCAL_URL = "http://localhost:8080"

# 公共 SearXNG 实例（仅用于测试，不建议生产使用）
FALLBACK_PUBLIC_URL = "https://searx.be"


class SearXNGManager:
    """
    SearXNG 搜索引擎管理器

    职责：
    - 检测和管理 SearXNG 实例连接
    - 提供搜索接口
    """

    def __init__(self, custom_url: Optional[str] = None):
        """
        初始化 SearXNG 管理器

        参数:
            custom_url: 自定义 SearXNG 地址，为 None 时使用默认地址
        """
        self._custom_url = custom_url
        self._active_url: Optional[str] = None

    def check_local_instance(self) -> bool:
        """
        检测本地 SearXNG Docker 实例是否运行

        返回:
            True 表示本地实例可用
        """
        try:
            response = requests.get(
                f"{DEFAULT_LOCAL_URL}/healthz",
                timeout=3
            )
            if response.status_code == 200:
                self._active_url = DEFAULT_LOCAL_URL
                logger.info("本地 SearXNG 实例可用: %s", DEFAULT_LOCAL_URL)
                return True
        except requests.RequestException:
            pass

        logger.info("本地 SearXNG 实例不可用")
        return False

    def get_search_url(self) -> str:
        """
        获取可用的 SearXNG 搜索 URL

        优先级：自定义地址 > 本地实例 > 公共实例

        返回:
            SearXNG 的搜索 API URL
        """
        if self._custom_url:
            return f"{self._custom_url}/search"

        if self._active_url:
            return f"{self._active_url}/search"

        # 尝试检测本地实例
        if self.check_local_instance():
            return f"{self._active_url}/search"

        # fallback 到公共实例
        logger.warning("使用公共 SearXNG 实例（仅用于测试）")
        return f"{FALLBACK_PUBLIC_URL}/search"

    def search(self, query: str, language: str = "zh-CN",
               result_count: int = 10) -> list[dict]:
        """
        执行搜索

        参数:
            query: 搜索关键词
            language: 搜索语言
            result_count: 结果数量

        返回:
            搜索结果列表
        """
        search_url = self.get_search_url()
        params = {
            "q": query,
            "format": "json",
            "language": language,
            "pageno": 1,
        }

        try:
            response = requests.get(search_url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()

            results = []
            for item in data.get("results", [])[:result_count]:
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": item.get("content", ""),
                    "source": item.get("engine", ""),
                })
            return results

        except Exception as e:
            logger.error("SearXNG 搜索失败: %s", e)
            return []

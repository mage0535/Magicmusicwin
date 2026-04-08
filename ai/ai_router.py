# -*- coding: utf-8 -*-
"""
AI 服务路由模块

根据用途（歌词生成/简谱生成/音乐生成）自动路由到不同的 AI 服务商。
支持多服务商切换和 fallback 机制。
"""

import json
import logging
from typing import Optional

from ai.llm_client import LLMClient
from ai.music_gen_client import MusicGenClient

logger = logging.getLogger(__name__)


class AIRouter:
    """
    AI 服务路由器

    职责：
    - 根据用途类型（lyrics/score/music）路由到合适的服务商
    - 管理多个 LLM 客户端和音乐生成客户端
    - 支持 fallback 机制：主服务不可用时自动切换到备用服务
    """

    def __init__(self, db_manager=None):
        """
        初始化 AI 路由器

        参数:
            db_manager: 数据库管理器，用于读取 API 配置
        """
        self.db_manager = db_manager

        # 按用途缓存的 LLM 客户端
        # 键: 用途类型（"llm_lyrics", "llm_score"）
        # 值: LLMClient 实例列表（按优先级排序）
        self._llm_clients: dict[str, list[LLMClient]] = {}

        # 音乐生成客户端
        self._music_client: Optional[MusicGenClient] = None

        # 加载配置
        self._load_providers()

    def _load_providers(self):
        """从数据库加载 AI 服务商配置"""
        if not self.db_manager:
            logger.warning("数据库管理器未设置，AI 服务不可用")
            return

        try:
            providers = self.db_manager.get_api_providers(enabled_only=True)

            for provider in providers:
                config = provider.get("config", {})
                if isinstance(config, str):
                    config = json.loads(config) if config else {}

                provider_type = provider.get("provider_type", "llm")
                api_key = config.get("api_key", "")
                api_url = config.get("api_url", "")
                model = config.get("model", "")

                if not api_key:
                    continue

                if provider_type in ("llm", "llm_lyrics", "llm_score"):
                    client = LLMClient(
                        api_key=api_key,
                        api_url=api_url or "https://api.openai.com/v1",
                        model=model or "gpt-4o-mini",
                    )
                    # 同时注册到通用 llm 和特定用途
                    for usage in ("llm", provider_type):
                        if usage not in self._llm_clients:
                            self._llm_clients[usage] = []
                        self._llm_clients[usage].append(client)

                elif provider_type == "music_gen":
                    self._music_client = MusicGenClient(
                        api_key=api_key,
                        api_url=api_url,
                    )

            logger.info(
                "AI 服务加载完成: %d 个 LLM 服务, %s音乐生成服务",
                sum(len(v) for v in self._llm_clients.values()),
                "有" if self._music_client else "无",
            )

        except Exception as e:
            logger.error("加载 AI 服务配置失败: %s", e)

    def get_llm_client(self, usage_type: str = "llm") -> Optional[LLMClient]:
        """
        获取 LLM 客户端

        参数:
            usage_type: 用途类型
                - "llm_lyrics": 歌词生成
                - "llm_score": 简谱生成
                - "llm": 通用

        返回:
            LLMClient 实例，无可用服务时返回 None
        """
        # 先尝试特定用途的客户端
        clients = self._llm_clients.get(usage_type, [])
        if clients:
            return clients[0]

        # fallback 到通用 LLM 客户端
        clients = self._llm_clients.get("llm", [])
        if clients:
            return clients[0]

        logger.warning("没有可用的 LLM 服务（用途: %s）", usage_type)
        return None

    def get_music_client(self) -> Optional[MusicGenClient]:
        """
        获取音乐生成客户端

        返回:
            MusicGenClient 实例，未配置时返回 None
        """
        return self._music_client

    def is_configured(self) -> bool:
        """检查是否至少配置了一个 AI 服务"""
        return bool(self._llm_clients) or self._music_client is not None

    def get_status(self) -> dict:
        """获取 AI 服务状态摘要"""
        return {
            "configured": self.is_configured(),
            "llm_count": sum(len(v) for v in self._llm_clients.values()),
            "music_gen": self._music_client is not None,
        }

    def reload(self):
        """重新加载服务商配置"""
        self._llm_clients.clear()
        self._music_client = None
        self._load_providers()

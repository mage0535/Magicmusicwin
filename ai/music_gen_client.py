# -*- coding: utf-8 -*-
"""
音乐生成 AI 客户端

调用外部音乐生成 AI 服务（如 Suno 等）生成音频文件。
"""

import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


class MusicGenClient:
    """
    音乐生成 AI 客户端

    通过 HTTP API 调用外部音乐生成服务，
    将文字描述或简谱转换为音频文件。
    """

    def __init__(
        self,
        api_key: str = "",
        api_url: str = "",
        timeout: float = 300.0,
    ):
        """
        初始化音乐生成客户端

        参数:
            api_key: API 密钥
            api_url: API 基础 URL
            timeout: 请求超时时间（秒），音乐生成通常较慢
        """
        self.api_key = api_key
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout

        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )

    async def generate_music(
        self,
        prompt: str,
        duration: int = 180,
        style: str = "",
        lyrics: str = "",
    ) -> bytes:
        """
        生成音乐

        参数:
            prompt: 音乐描述提示词
            duration: 目标时长（秒）
            style: 音乐风格
            lyrics: 歌词文本（如果需要配唱）

        返回:
            音频文件的二进制数据（WAV 格式）
        """
        if not self.api_url:
            raise RuntimeError(
                "音乐生成服务未配置。请前往 [设置 → AI 服务配置] 添加音乐生成服务。"
            )

        payload = {
            "prompt": prompt,
            "duration": duration,
            "style": style,
        }
        if lyrics:
            payload["lyrics"] = lyrics

        try:
            response = await self._client.post(
                f"{self.api_url}/generate",
                json=payload,
            )
            response.raise_for_status()

            logger.info("音乐生成完成，大小: %d bytes", len(response.content))
            return response.content

        except httpx.HTTPStatusError as e:
            logger.error("音乐生成 API 失败: %s", e.response.status_code)
            raise RuntimeError(f"音乐生成失败: HTTP {e.response.status_code}") from e
        except Exception as e:
            logger.error("音乐生成出错: %s", e)
            raise RuntimeError(f"音乐生成出错: {e}") from e

    async def close(self):
        """关闭 HTTP 客户端"""
        await self._client.aclose()

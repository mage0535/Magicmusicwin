# -*- coding: utf-8 -*-
"""
编曲流程引擎

管理从词谱到编曲方案（及音频生成）的完整流程
"""

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ArrangementEngine:
    """
    编曲流程引擎

    职责：
    - 分析歌词和简谱的风格适配
    - 生成编曲方案文档
    - 调用音乐 AI 生成音频（如配置了音乐生成服务）
    """

    def __init__(self, ai_router=None):
        self.ai_router = ai_router

    async def analyze_style(
        self, lyrics: str, score: str, params: dict
    ) -> dict[str, Any]:
        """分析风格并生成编曲建议"""
        if not self.ai_router:
            return {"error": "AI 服务未配置"}

        llm = self.ai_router.get_llm_client()
        if not llm:
            return {"error": "无可用服务"}

        prompt = f"""分析以下歌词和简谱，给出编曲建议：

歌词：
{lyrics}

简谱：
{score}

风格参数：{params}

请输出编曲方案，包含：乐器配置、段落编配、动态层次、关键音色描述"""

        try:
            response = await llm.generate(prompt=prompt, temperature=0.7)
            return {"arrangement_plan": response}
        except Exception as e:
            return {"error": str(e)}

    async def generate_arrangement(self, plan: dict) -> Optional[bytes]:
        """
        调用音乐 AI 生成音频

        在生成音频前会检测 FFmpeg 是否可用（音频处理依赖 FFmpeg）。

        参数:
            plan: 编曲方案

        返回:
            音频数据（WAV），未配置音乐服务或 FFmpeg 不可用时返回 None
        """
        # 按需检测 FFmpeg（编曲/音频操作时才检查）
        try:
            from utils.ffmpeg_checker import check_ffmpeg
            if not check_ffmpeg():
                logger.warning("编曲操作需要 FFmpeg，但未检测到 FFmpeg")
                return None
        except Exception as e:
            logger.warning("FFmpeg 检测出错: %s", e)

        if not self.ai_router:
            return None

        music_client = self.ai_router.get_music_client()
        if not music_client:
            logger.warning("音乐生成服务未配置")
            return None

        try:
            prompt = plan.get("arrangement_plan", "")
            return await music_client.generate_music(
                prompt=prompt,
                style=plan.get("style", ""),
                lyrics=plan.get("lyrics", ""),
            )
        except Exception as e:
            logger.error("音乐生成失败: %s", e)
            return None

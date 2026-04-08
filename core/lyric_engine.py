# -*- coding: utf-8 -*-
"""
作词流程引擎

管理从用户描述到歌词成品的完整流程：
描述 → 关键字分析 → 参考检索 → AI 生成歌词 → 用户确认/修改
"""

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class LyricEngine:
    """
    作词流程引擎

    职责：
    - 分析用户的创作需求
    - 提取关键词和灵感元素
    - 调用 AI 生成歌词
    - 支持多轮修改和优化
    """

    def __init__(self, ai_router=None, skill_registry=None):
        self.ai_router = ai_router
        self.skill_registry = skill_registry

    async def analyze_request(self, user_input: str) -> dict[str, Any]:
        """
        分析用户的创作需求，提取关键信息

        参数:
            user_input: 用户的灵感描述

        返回:
            分析结果字典：theme, mood, style, keywords, references
        """
        if not self.ai_router:
            return {"error": "AI 服务未配置"}

        llm = self.ai_router.get_llm_client("llm_lyrics")
        if not llm:
            return {"error": "无可用的 LLM 服务"}

        prompt = f"""请分析以下音乐创作需求，提取关键信息：

用户描述：{user_input}

请以JSON格式输出：
{{
    "theme": "主题",
    "mood": ["情绪1", "情绪2"],
    "style": "风格",
    "keywords": ["关键词1", "关键词2", "关键词3"],
    "target_audience": "目标听众",
    "references": ["参考歌曲1"]
}}"""

        try:
            response = await llm.generate(prompt=prompt, temperature=0.5)
            import json
            # 尝试提取 JSON
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
            return {"raw_analysis": response}
        except Exception as e:
            logger.error("需求分析失败: %s", e)
            return {"error": str(e)}

    async def generate_lyrics(
        self,
        brief: dict[str, Any],
        style: str = "流行",
        structure: str = "Verse-Chorus-Verse-Chorus-Bridge-Chorus",
    ) -> str:
        """
        调用 AI 生成歌词

        参数:
            brief: 创作提纲（包含 theme, mood, keywords 等）
            style: 音乐风格
            structure: 歌曲结构

        返回:
            生成的歌词文本
        """
        if not self.ai_router:
            return "AI 服务未配置"

        llm = self.ai_router.get_llm_client("llm_lyrics")
        if not llm:
            return "无可用的歌词生成服务"

        prompt = f"""请创作一首歌词。

创作提纲：
- 主题：{brief.get('theme', '未指定')}
- 情绪：{', '.join(brief.get('mood', ['未指定']))}
- 风格：{style}
- 关键词：{', '.join(brief.get('keywords', []))}
- 结构：{structure}

要求：
1. 歌词要有画面感和情绪感
2. 副歌部分要有记忆点（hook）
3. 押韵自然，不刻意
4. 用 [段落标记] 区分结构

请直接输出歌词："""

        try:
            return await llm.generate(prompt=prompt, temperature=0.9, max_tokens=2000)
        except Exception as e:
            logger.error("歌词生成失败: %s", e)
            return f"歌词生成失败：{e}"

    async def refine_lyrics(self, lyrics: str, feedback: str) -> str:
        """
        根据用户反馈修改歌词

        参数:
            lyrics: 当前歌词
            feedback: 用户的修改意见

        返回:
            修改后的歌词
        """
        if not self.ai_router:
            return lyrics

        llm = self.ai_router.get_llm_client("llm_lyrics")
        if not llm:
            return lyrics

        prompt = f"""请根据以下反馈修改歌词：

当前歌词：
{lyrics}

修改意见：
{feedback}

请保持原有风格和结构，只针对反馈进行调整。直接输出修改后的完整歌词："""

        try:
            return await llm.generate(prompt=prompt, temperature=0.7)
        except Exception as e:
            logger.error("歌词修改失败: %s", e)
            return lyrics

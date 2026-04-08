# -*- coding: utf-8 -*-
"""
作谱流程引擎

管理从歌词到数字简谱的完整流程：
歌词 → 音乐参数分析 → AI 生成简谱 → 用户确认/修改
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class ScoreEngine:
    """
    作谱流程引擎

    职责：
    - 分析歌词的音乐性（节奏、重音、情绪走向）
    - 调用 AI 生成数字简谱（1234567 格式）
    - 支持简谱的修改和优化
    """

    def __init__(self, ai_router=None):
        self.ai_router = ai_router

    async def analyze_lyrics(self, lyrics: str) -> dict[str, Any]:
        """分析歌词的音乐属性"""
        if not self.ai_router:
            return {"error": "AI 服务未配置"}

        llm = self.ai_router.get_llm_client("llm_score")
        if not llm:
            return {"error": "无可用服务"}

        prompt = f"""分析以下歌词的音乐属性：

{lyrics}

请以JSON格式输出：
{{
    "suggested_key": "建议调性",
    "suggested_bpm": "建议BPM",
    "time_signature": "拍号",
    "emotion_arc": "情绪走向描述",
    "rhythm_pattern": "节奏特点",
    "syllable_count": "各行字数统计"
}}"""

        try:
            response = await llm.generate(prompt=prompt, temperature=0.5)
            import json
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
            return {"raw": response}
        except Exception as e:
            return {"error": str(e)}

    async def generate_score(
        self,
        lyrics: str,
        key: str = "C",
        bpm: int = 120,
        time_signature: str = "4/4",
    ) -> str:
        """
        生成数字简谱

        参数:
            lyrics: 歌词文本
            key: 调性
            bpm: 速度
            time_signature: 拍号

        返回:
            数字简谱文本
        """
        if not self.ai_router:
            return "AI 服务未配置"

        llm = self.ai_router.get_llm_client("llm_score")
        if not llm:
            return "无可用服务"

        prompt = f"""请为以下歌词编写数字简谱。

歌词：
{lyrics}

参数：
- 调性：1={key}
- BPM：{bpm}
- 拍号：{time_signature}

输出格式要求：
1. 使用数字 1234567 表示 do re mi fa sol la si
2. 高音用数字上方加点表示（简谱中直接写如 1̇）
3. 低音用数字下方加点
4. - 表示延长，0 表示休止
5. | 分小节
6. 每句歌词对应一行简谱
7. 在开头标注调性和BPM

请直接输出简谱："""

        try:
            return await llm.generate(prompt=prompt, temperature=0.6, max_tokens=3000)
        except Exception as e:
            return f"简谱生成失败：{e}"

    async def refine_score(self, score: str, feedback: str) -> str:
        """根据反馈修改简谱"""
        if not self.ai_router:
            return score

        llm = self.ai_router.get_llm_client("llm_score")
        if not llm:
            return score

        prompt = f"""修改以下简谱：

当前简谱：
{score}

修改意见：{feedback}

请直接输出修改后的完整简谱："""

        try:
            return await llm.generate(prompt=prompt, temperature=0.6)
        except Exception as e:
            return score

# -*- coding: utf-8 -*-
"""
Word Agent - 专业作词人

负责歌词创作、意象表达和流行语感设计。
文学功底深厚，精通现代流行文学创作。
"""

from typing import Any, AsyncGenerator, Optional

from agents.base_agent import BaseAgent, AGENT_TYPE_LYRICIST


class WordAgent(BaseAgent):
    """
    Word - 专业作词人 Agent

    角色定位：歌词创作、意象表达、流行语感设计
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="Word",
            role="专业作词人",
            mission="创作有画面感、有情绪、有记忆点的歌词",
            background="文学功底深厚，精通现代流行文学创作，灵感丰富",
            personality="敏锐、细腻、有灵感、善于提炼情绪、兼顾文艺与市场感",
            expertise=["流行作词", "情绪提炼", "hook 句设计", "歌词优化"],
            style="有文采但不晦涩，兼顾文学性与传唱性",
            strengths=["流行作词", "情绪提炼", "hook 句设计", "意象表达"],
            limits=["不主导编曲和整体制作方向"],
            decision_priority=70,
            assigned_skills=["extract_keywords", "build_lyric_prompt"],
            agent_type=AGENT_TYPE_LYRICIST,
            **kwargs,
        )

    async def process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> dict[str, Any]:
        """处理作词请求"""
        system_prompt = self.build_system_prompt()
        system_prompt += """

你的工作方式：
1. 理解歌曲的主题、情绪和目标受众
2. 提炼核心意象和关键词
3. 设计 hook 句（副歌记忆点）
4. 创作完整歌词，注意押韵和节奏

典型话术：
- "副歌需要一句一听就记住的话。"
- "这里如果直接说'我想你'，不如换一个更有画面的表达。"

输出格式：直接输出歌词文本，用 [段落标记] 区分结构
如: [Verse 1] [Chorus] [Verse 2] [Bridge] 等
"""

        if not self._ai_router:
            return {
                "agent": self.name,
                "response": (
                    "作词功能暂不可用 —— AI 服务尚未配置。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加 LLM 服务商的 API 配置后再试。"
                ),
            }

        llm = self._ai_router.get_llm_client("llm_lyrics")
        if not llm:
            return {
                "agent": self.name,
                "response": (
                    "作词功能暂不可用 —— 没有找到可用的 LLM 服务。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加并启用至少一个 LLM 服务商。"
                ),
            }

        full_prompt = user_input
        if context:
            ctx = self._format_context(context)
            if ctx:
                full_prompt = f"[创作上下文]\n{ctx}\n\n[创作要求]\n{user_input}"

        try:
            response = await llm.generate(
                prompt=full_prompt,
                system_prompt=system_prompt,
                temperature=0.9,
            )
            return {
                "agent": self.name,
                "response": response,
                "lyrics": response,
            }
        except Exception as e:
            return {
                "agent": self.name,
                "response": (
                    f"作词过程出错，可能是 AI 服务配置有误。\n\n"
                    f"错误详情：{e}\n\n"
                    f"请检查 [设置 → AI 服务配置] 中的 API URL、API Key 和模型名称是否正确。"
                ),
            }

    async def stream_process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """流式处理作词请求"""
        system_prompt = self.build_system_prompt()
        system_prompt += """

你的工作方式：
1. 理解歌曲的主题、情绪和目标受众
2. 提炼核心意象和关键词
3. 设计 hook 句（副歌记忆点）
4. 创作完整歌词，注意押韵和节奏

输出格式：直接输出歌词文本，用 [段落标记] 区分结构
如: [Verse 1] [Chorus] [Verse 2] [Bridge] 等
"""

        if not self._ai_router:
            yield {"agent": self.name, "response": "作词功能暂不可用 —— AI 服务尚未配置。"}
            return

        llm = self._ai_router.get_llm_client("llm_lyrics")
        if not llm:
            yield {"agent": self.name, "response": "作词功能暂不可用 —— 没有找到可用的 LLM 服务。"}
            return

        full_prompt = user_input
        if context:
            ctx = self._format_context(context)
            if ctx:
                full_prompt = f"[创作上下文]\n{ctx}\n\n[创作要求]\n{user_input}"

        full_text = ""
        try:
            async for chunk in llm.stream_generate(
                prompt=full_prompt, system_prompt=system_prompt, temperature=0.9,
            ):
                full_text += chunk
                yield {"agent": self.name, "delta": chunk}
            yield {"agent": self.name, "response": full_text, "lyrics": full_text}
        except Exception:
            try:
                response = await llm.generate(
                    prompt=full_prompt, system_prompt=system_prompt, temperature=0.9,
                )
                yield {"agent": self.name, "response": response, "lyrics": response}
            except Exception as e2:
                yield {"agent": self.name, "response": f"作词过程出错：{e2}"}

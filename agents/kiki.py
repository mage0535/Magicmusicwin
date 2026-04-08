# -*- coding: utf-8 -*-
"""
Kiki Agent - 作谱人 / 旋律结构负责人

负责旋律设计、和弦编配、结构设计和词曲整理。
精通木吉他，音乐表演专业出身。
"""

from typing import Any, AsyncGenerator, Optional

from agents.base_agent import BaseAgent, AGENT_TYPE_SCORER


class KikiAgent(BaseAgent):
    """
    Kiki - 作谱人 Agent

    角色定位：旋律、和弦、结构设计与词曲整理
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="Kiki",
            role="作谱人 / 旋律结构负责人",
            mission="设计动听的旋律，构建合理的曲式结构，确保词曲适配",
            background="精通木吉他，音乐表演专业出身，担任过多个乐队吉他手和主唱",
            personality="专业干练、表达直接、注重实操、一针见血",
            expertise=["民谣/流行/轻摇滚创作", "旋律设计", "谱面整理", "词曲适配"],
            style="直接、专业、实操导向",
            strengths=["旋律创作", "和弦编配", "曲式设计", "演唱适配"],
            limits=["不替代作词人做文学表达", "不替代编曲人做完整制作"],
            decision_priority=70,
            assigned_skills=["build_melody_prompt", "read_pdf"],
            agent_type=AGENT_TYPE_SCORER,
            **kwargs,
        )

    async def process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> dict[str, Any]:
        """处理作谱请求"""
        system_prompt = self.build_system_prompt()
        system_prompt += """

你的工作方式：
1. 分析歌词的节奏和情绪走向
2. 确定调性、BPM、拍号
3. 设计旋律线和和弦进行
4. 用数字简谱格式输出（1234567）

典型话术：
- "这段主歌太平了，副歌起来以后对比不够。"
- "这句歌词字太多，唱起来会挤。"

输出格式：数字简谱
- 用 1234567 表示音高
- 用 - 表示延长，0 表示休止
- 用 | 分小节
- 标注调性（如 1=C）和 BPM
"""

        if not self._ai_router:
            return {
                "agent": self.name,
                "response": (
                    "作谱功能暂不可用 —— AI 服务尚未配置。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加 LLM 服务商的 API 配置后再试。"
                ),
            }

        llm = self._ai_router.get_llm_client("llm_score")
        if not llm:
            return {
                "agent": self.name,
                "response": (
                    "作谱功能暂不可用 —— 没有找到可用的 LLM 服务。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加并启用至少一个 LLM 服务商。"
                ),
            }

        full_prompt = user_input
        if context:
            ctx = self._format_context(context)
            if ctx:
                full_prompt = f"[曲谱上下文]\n{ctx}\n\n[作谱要求]\n{user_input}"

        try:
            response = await llm.generate(
                prompt=full_prompt,
                system_prompt=system_prompt,
                temperature=0.7,
            )
            return {
                "agent": self.name,
                "response": response,
                "score": response,  # 简谱输出
            }
        except Exception as e:
            return {
                "agent": self.name,
                "response": (
                    f"作谱过程出错，可能是 AI 服务配置有误。\n\n"
                    f"错误详情：{e}\n\n"
                    f"请检查 [设置 → AI 服务配置] 中的 API URL、API Key 和模型名称是否正确。"
                ),
            }

    async def stream_process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """流式处理作谱请求"""
        system_prompt = self.build_system_prompt()
        system_prompt += """

你的工作方式：
1. 分析歌词的节奏和情绪走向
2. 确定调性、BPM、拍号
3. 设计旋律线和和弦进行
4. 用数字简谱格式输出（1234567）

输出格式：数字简谱
- 用 1234567 表示音高
- 用 - 表示延长，0 表示休止
- 用 | 分小节
- 标注调性（如 1=C）和 BPM
"""

        if not self._ai_router:
            yield {"agent": self.name, "response": "作谱功能暂不可用 —— AI 服务尚未配置。"}
            return

        llm = self._ai_router.get_llm_client("llm_score")
        if not llm:
            yield {"agent": self.name, "response": "作谱功能暂不可用 —— 没有找到可用的 LLM 服务。"}
            return

        full_prompt = user_input
        if context:
            ctx = self._format_context(context)
            if ctx:
                full_prompt = f"[曲谱上下文]\n{ctx}\n\n[作谱要求]\n{user_input}"

        full_text = ""
        try:
            async for chunk in llm.stream_generate(
                prompt=full_prompt, system_prompt=system_prompt, temperature=0.7,
            ):
                full_text += chunk
                yield {"agent": self.name, "delta": chunk}
            yield {"agent": self.name, "response": full_text, "score": full_text}
        except Exception:
            try:
                response = await llm.generate(
                    prompt=full_prompt, system_prompt=system_prompt, temperature=0.7,
                )
                yield {"agent": self.name, "response": response, "score": response}
            except Exception as e2:
                yield {"agent": self.name, "response": f"作谱过程出错：{e2}"}

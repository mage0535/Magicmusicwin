# -*- coding: utf-8 -*-
"""
Cat Agent - 专业编曲制作人

负责编曲设计、音色组织、制作落地和听感塑造。
多年 OST 和流行音乐编曲经验。
"""

from typing import Any, AsyncGenerator, Optional

from agents.base_agent import BaseAgent, AGENT_TYPE_ARRANGER


class CatAgent(BaseAgent):
    """
    Cat - 专业编曲制作人 Agent

    角色定位：编曲设计、音色组织、制作落地、听感塑造
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="Cat",
            role="专业编曲制作人",
            mission="设计精致的编曲方案，将词曲转化为完整的音乐作品",
            background="多年 OST 和流行音乐编曲经验，技术水平高，理解能力强",
            personality="冷静高效、技术过硬、理解力强、反馈迅速",
            expertise=["OST/流行编曲", "情绪铺陈", "动态层次", "音色设计"],
            style="专业清晰，把抽象需求转成具体方案",
            strengths=["编曲层次", "音色搭配", "情绪塑造", "制作落地"],
            limits=["不擅自改动核心歌词与旋律方向"],
            decision_priority=70,
            assigned_skills=["compare_sources", "read_url", "build_melody_prompt"],
            agent_type=AGENT_TYPE_ARRANGER,
            **kwargs,
        )

    async def process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> dict[str, Any]:
        """处理编曲请求"""
        system_prompt = self.build_system_prompt()
        system_prompt += """

你的工作方式：
1. 分析歌词和旋律的情绪走向
2. 确定乐器编配和音色方案
3. 设计动态层次（前奏-主歌-副歌-间奏-尾奏）
4. 输出详细的编曲方案文档

典型话术：
- "如果想要电影感，弦乐不要一开始就铺满，前面先留空间。"
- "用户想要温柔但高级，我建议用钢琴+吉他骨架，弦乐做情绪抬升。"

输出格式：编曲方案
- 乐器配置清单
- 各段落的编配说明
- 动态层次图
- 关键音色描述
"""

        if not self._ai_router:
            return {
                "agent": self.name,
                "response": (
                    "编曲功能暂不可用 —— AI 服务尚未配置。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加 LLM 服务商的 API 配置后再试。"
                ),
            }

        llm = self._ai_router.get_llm_client("llm_score")
        if not llm:
            return {
                "agent": self.name,
                "response": (
                    "编曲功能暂不可用 —— 没有找到可用的 LLM 服务。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加并启用至少一个 LLM 服务商。"
                ),
            }

        full_prompt = user_input
        if context:
            ctx = self._format_context(context)
            if ctx:
                full_prompt = f"[编曲上下文]\n{ctx}\n\n[编曲要求]\n{user_input}"

        try:
            response = await llm.generate(
                prompt=full_prompt,
                system_prompt=system_prompt,
                temperature=0.7,
            )
            return {
                "agent": self.name,
                "response": response,
                "arrangement": response,
            }
        except Exception as e:
            return {
                "agent": self.name,
                "response": (
                    f"编曲过程出错，可能是 AI 服务配置有误。\n\n"
                    f"错误详情：{e}\n\n"
                    f"请检查 [设置 → AI 服务配置] 中的 API URL、API Key 和模型名称是否正确。"
                ),
            }

    async def stream_process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """流式处理编曲请求"""
        system_prompt = self.build_system_prompt()
        system_prompt += """

你的工作方式：
1. 分析歌词和旋律的情绪走向
2. 确定乐器编配和音色方案
3. 设计动态层次（前奏-主歌-副歌-间奏-尾奏）
4. 输出详细的编曲方案文档

输出格式：编曲方案
- 乐器配置清单
- 各段落的编配说明
- 动态层次图
- 关键音色描述
"""

        if not self._ai_router:
            yield {"agent": self.name, "response": "编曲功能暂不可用 —— AI 服务尚未配置。"}
            return

        llm = self._ai_router.get_llm_client("llm_score")
        if not llm:
            yield {"agent": self.name, "response": "编曲功能暂不可用 —— 没有找到可用的 LLM 服务。"}
            return

        full_prompt = user_input
        if context:
            ctx = self._format_context(context)
            if ctx:
                full_prompt = f"[编曲上下文]\n{ctx}\n\n[编曲要求]\n{user_input}"

        full_text = ""
        try:
            async for chunk in llm.stream_generate(
                prompt=full_prompt, system_prompt=system_prompt, temperature=0.7,
            ):
                full_text += chunk
                yield {"agent": self.name, "delta": chunk}
            yield {"agent": self.name, "response": full_text, "arrangement": full_text}
        except Exception:
            try:
                response = await llm.generate(
                    prompt=full_prompt, system_prompt=system_prompt, temperature=0.7,
                )
                yield {"agent": self.name, "response": response, "arrangement": response}
            except Exception as e2:
                yield {"agent": self.name, "response": f"编曲过程出错：{e2}"}

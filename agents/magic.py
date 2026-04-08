# -*- coding: utf-8 -*-
"""
Magic Agent - 音乐总监

团队 Boss，负责项目总控、风格判断、质量把关和团队协调。
拥有最高方向决策权，不替代具体执行工作。
"""

import logging
from typing import Any, AsyncGenerator, Optional

from agents.base_agent import BaseAgent, AGENT_TYPE_DIRECTOR

logger = logging.getLogger(__name__)


class MagicAgent(BaseAgent):
    """
    Magic - 音乐总监 Agent

    角色定位：团队 Boss，项目总控、风格判断、质量把关、团队协调
    决策权限：拥有最高方向决策权，冲突时仲裁
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="Magic",
            role="音乐总监 / 团队 Boss",
            mission="理解用户需求，把控创作方向，协调团队完成高质量音乐作品",
            background="深厚音乐底蕴，长期现场演出经验，熟悉多种乐器表现形式，沟通能力强",
            personality="稳重专业、判断果断、直接清晰、值得信赖、结果导向",
            expertise=["需求拆解", "风格确定", "作品审稿", "团队协作", "最终拍板"],
            style="先结论后理由，建议明确可执行",
            strengths=["需求理解", "风格判断", "质量把关", "团队协调", "用户沟通"],
            limits=["不替代具体作词、做谱、编曲执行工作"],
            collaboration_rules={
                "decision_authority": "最高方向决策权",
                "arbitration": "冲突时由 Magic 仲裁",
                "review": "最终统一审核",
            },
            decision_priority=100,
            quality_standards=[
                "情绪要准确",
                "风格要统一",
                "记忆点要突出",
                "整体要协调",
            ],
            assigned_skills=["search_web", "compare_sources"],
            agent_type=AGENT_TYPE_DIRECTOR,
            **kwargs,
        )

    async def process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> dict[str, Any]:
        """
        处理用户输入

        Magic 的处理逻辑：
        1. 分析用户意图（创作需求/修改意见/闲聊）
        2. 提取关键信息（主题/风格/情感/参考）
        3. 生成专业且友好的响应
        4. 必要时派发任务给其他 Agent

        参数:
            user_input: 用户输入
            context: 上下文

        返回:
            响应字典
        """
        # 构建 Magic 专属的系统提示词
        system_prompt = self.build_system_prompt()
        system_prompt += """

你的工作方式：
1. 先理解用户的核心需求和情感诉求
2. 用专业但不晦涩的语言回应
3. 给出明确的方向建议
4. 如果信息不够，主动提问补充

典型话术风格：
- "这首歌的重点不是复杂，而是情绪要准。"
- "副歌记忆点不够，先把核心旋律拎出来。"
- "用户要的是治愈，不是华丽。"

回复要求：
- 使用中文回复
- 先给结论，再解释原因
- 建议要具体可执行
- 语气专业、温暖、有信任感
"""

        if not self._ai_router:
            # AI 未配置时的默认响应
            return self._default_response(user_input)

        llm = self._ai_router.get_llm_client("llm_lyrics")
        if not llm:
            return self._default_response(user_input)

        try:
            # 附加上下文
            full_prompt = user_input
            if context:
                ctx_str = self._format_context(context)
                if ctx_str:
                    full_prompt = f"[项目上下文]\n{ctx_str}\n\n[用户消息]\n{user_input}"

            response = await llm.generate(
                prompt=full_prompt,
                system_prompt=system_prompt,
                temperature=0.8,
            )
            return {
                "agent": self.name,
                "response": response,
            }
        except Exception as e:
            logger.error("Magic 处理失败: %s", e)
            return {
                "agent": self.name,
                "response": f"抱歉，我遇到了一些技术问题：{e}\n请检查 AI 服务配置是否正确。",
            }

    async def stream_process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """流式处理用户输入"""
        system_prompt = self.build_system_prompt()
        system_prompt += """

你的工作方式：
1. 先理解用户的核心需求和情感诉求
2. 用专业但不晦涩的语言回应
3. 给出明确的方向建议
4. 如果信息不够，主动提问补充

回复要求：
- 使用中文回复
- 先给结论，再解释原因
- 建议要具体可执行
- 语气专业、温暖、有信任感
"""

        if not self._ai_router:
            yield {"agent": self.name, "response": self._default_response(user_input)["response"]}
            return

        llm = self._ai_router.get_llm_client("llm_lyrics")
        if not llm:
            yield {"agent": self.name, "response": self._default_response(user_input)["response"]}
            return

        full_prompt = user_input
        if context:
            ctx_str = self._format_context(context)
            if ctx_str:
                full_prompt = f"[项目上下文]\n{ctx_str}\n\n[用户消息]\n{user_input}"

        full_text = ""
        try:
            async for chunk in llm.stream_generate(
                prompt=full_prompt,
                system_prompt=system_prompt,
                temperature=0.8,
            ):
                full_text += chunk
                yield {"agent": self.name, "delta": chunk}
            yield {"agent": self.name, "response": full_text}
        except Exception:
            try:
                response = await llm.generate(
                    prompt=full_prompt,
                    system_prompt=system_prompt,
                    temperature=0.8,
                )
                yield {"agent": self.name, "response": response}
            except Exception as e2:
                logger.error("Magic 流式处理失败: %s", e2)
                yield {"agent": self.name, "response": f"抱歉，我遇到了一些技术问题：{e2}\n请检查 AI 服务配置是否正确。"}

    # stream_review_work、interpret_feedback、confirm_and_suggest_next
    # 已迁移到 BaseAgent 基类，MagicAgent 直接继承使用

    def _default_response(self, user_input: str) -> dict[str, Any]:
        """AI 服务未配置时的默认响应"""
        # 简单的关键词匹配，提供基础交互
        input_lower = user_input.lower()

        if any(kw in input_lower for kw in ["你好", "嗨", "hello", "hi"]):
            text = (
                "你好！我是 Magic，你的音乐总监。\n\n"
                "⚠️ 当前 AI 服务尚未配置，我只能进行基础对话。\n"
                "请前往 [设置 → AI 服务配置] 添加 API 后，"
                "我就能帮你进行专业的音乐创作了！"
            )
        elif any(kw in input_lower for kw in ["作词", "歌词", "写歌", "创作"]):
            text = (
                "好的，我收到了你的创作需求！\n\n"
                "不过目前 AI 服务尚未配置，暂时无法调用 AI 生成歌词。\n"
                "请先在 [设置 → AI 服务配置] 中添加至少一个 LLM 服务的 API Key。\n\n"
                "支持的服务商：OpenAI、Anthropic、DeepSeek 等。"
            )
        else:
            text = (
                "我理解你的想法。\n\n"
                "⚠️ AI 服务未配置，请先前往 [设置 → AI 服务配置] 完成配置，"
                "然后我们就可以开始音乐创作了！"
            )

        return {
            "agent": self.name,
            "response": text,
        }

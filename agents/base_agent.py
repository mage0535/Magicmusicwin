# -*- coding: utf-8 -*-
"""
Agent 基类模块

定义所有 AI Agent 的统一接口和基础行为。
每个 Agent 拥有独立的角色设定、专业能力和协作规则。
"""

import logging
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator, Optional

logger = logging.getLogger(__name__)

# Agent 类型常量
AGENT_TYPE_DIRECTOR = "director"      # 音乐总监
AGENT_TYPE_LYRICIST = "lyricist"      # 作词人
AGENT_TYPE_SCORER = "scorer"          # 作谱人
AGENT_TYPE_ARRANGER = "arranger"      # 编曲人
AGENT_TYPE_CUSTOM = "custom"          # 用户自定义

# 可序列化的属性名列表（用于 to_dict / from_dict）
_SERIALIZABLE_FIELDS = [
    "name", "role", "mission", "background", "personality",
    "expertise", "style", "strengths", "limits",
    "input_format", "output_format",
    "collaboration_rules", "decision_priority", "quality_standards",
    "assigned_skills", "enabled", "agent_type",
]


@dataclass
class BaseAgent:
    """
    Agent 基类

    所有 Agent（Magic/Word/Kiki/Cat 及用户自定义）都基于此类。
    定义了 Agent 的完整属性和基础行为接口。
    """

    # === 身份信息 ===
    name: str = ""                          # Agent 名称
    role: str = ""                          # 角色定位
    mission: str = ""                       # 核心使命

    # === 人设信息 ===
    background: str = ""                    # 背景设定
    personality: str = ""                   # 性格特征
    expertise: list[str] = field(default_factory=list)  # 专业能力列表
    style: str = ""                         # 表达风格
    strengths: list[str] = field(default_factory=list)  # 擅长项
    limits: list[str] = field(default_factory=list)     # 工作边界

    # === 输入输出 ===
    input_format: str = "text"              # 接收输入类型
    output_format: str = "text"             # 默认输出格式

    # === 协作规则 ===
    collaboration_rules: dict = field(default_factory=dict)  # 协作规则
    decision_priority: int = 0              # 决策优先级（数字越大优先级越高）
    quality_standards: list[str] = field(default_factory=list)  # 质量标准

    # === 技能与状态 ===
    assigned_skills: list[str] = field(default_factory=list)  # 分配的 Skill 列表
    enabled: bool = True                    # 是否启用

    # === 类型标识 ===
    agent_type: str = AGENT_TYPE_CUSTOM     # Agent 类型

    # === 运行时依赖（不序列化） ===
    _ai_router: Any = field(default=None, repr=False)
    _db_manager: Any = field(default=None, repr=False)
    _skill_registry: Any = field(default=None, repr=False)

    def set_dependencies(self, ai_router=None, db_manager=None, skill_registry=None):
        """
        设置运行时依赖

        参数:
            ai_router: AI 服务路由器
            db_manager: 数据库管理器
            skill_registry: Skill 注册表
        """
        self._ai_router = ai_router
        self._db_manager = db_manager
        self._skill_registry = skill_registry

    # ------------------------------------------------------------------
    # 序列化 / 反序列化
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """将 Agent 属性序列化为字典（仅包含可持久化的字段）"""
        return {k: getattr(self, k) for k in _SERIALIZABLE_FIELDS}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BaseAgent":
        """
        从字典创建 Agent 实例

        支持从数据库记录或 YAML 数据恢复 Agent。
        会自动过滤掉不属于 BaseAgent 的字段。
        """
        # 如果 data 中有 config 子字典（数据库格式），展开合并
        if "config" in data and isinstance(data["config"], dict):
            merged = dict(data["config"])
            for k in ("name", "role", "enabled"):
                if k in data:
                    merged[k] = data[k]
            data = merged

        kwargs = {}
        for k in _SERIALIZABLE_FIELDS:
            if k in data:
                val = data[k]
                # 类型修正
                if k == "decision_priority":
                    val = int(val) if val is not None else 0
                elif k == "enabled":
                    val = bool(val) if not isinstance(val, bool) else val
                elif k in ("expertise", "strengths", "limits",
                           "quality_standards", "assigned_skills"):
                    if isinstance(val, str):
                        val = [s.strip() for s in val.split(",") if s.strip()]
                elif k == "collaboration_rules":
                    if isinstance(val, str):
                        import json
                        try:
                            val = json.loads(val)
                        except (json.JSONDecodeError, TypeError):
                            val = {}
                kwargs[k] = val
        return cls(**kwargs)

    def build_system_prompt(self) -> str:
        """
        构建 Agent 的系统提示词

        将 Agent 的角色设定、人格特征等信息组织为 LLM 系统提示词。

        返回:
            系统提示词字符串
        """
        parts = [
            f"你是 {self.name}，{self.role}。",
            f"\n核心使命：{self.mission}",
            f"\n背景：{self.background}",
            f"\n性格特征：{self.personality}",
            f"\n表达风格：{self.style}",
        ]

        if self.expertise:
            parts.append(f"\n专业能力：{'、'.join(self.expertise)}")

        if self.strengths:
            parts.append(f"\n擅长：{'、'.join(self.strengths)}")

        if self.limits:
            parts.append(f"\n工作边界：{'、'.join(self.limits)}")

        if self.quality_standards:
            parts.append(f"\n质量标准：{'、'.join(self.quality_standards)}")

        return "\n".join(parts)

    async def process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> dict[str, Any]:
        """
        处理用户输入并生成响应

        这是 Agent 的核心方法，子类应重写此方法以实现特定的处理逻辑。

        参数:
            user_input: 用户输入文本
            context: 上下文信息（项目记忆、会话历史等）

        返回:
            响应字典，包含 agent(名称)、response(文本)、
            以及可选的 lyrics/score/arrangement 等产出
        """
        # 获取 LLM 客户端
        if not self._ai_router:
            return {
                "agent": self.name,
                "response": (
                    "该功能暂不可用 —— AI 服务尚未配置。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加 LLM 服务商的 API 配置后再试。"
                ),
            }

        llm = self._ai_router.get_llm_client()
        if not llm:
            return {
                "agent": self.name,
                "response": (
                    "该功能暂不可用 —— 没有找到可用的 LLM 服务。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加并启用至少一个 LLM 服务商。"
                ),
            }

        # 构建提示词
        system_prompt = self.build_system_prompt()
        if context:
            # 附加上下文信息
            ctx_str = self._format_context(context)
            system_prompt += f"\n\n当前上下文：\n{ctx_str}"

        try:
            response = await llm.generate(
                prompt=user_input,
                system_prompt=system_prompt,
            )
            return {
                "agent": self.name,
                "response": response,
            }
        except Exception as e:
            logger.error("%s 处理失败: %s", self.name, e)
            return {
                "agent": self.name,
                "response": (
                    f"处理过程出错，可能是 AI 服务配置有误。\n\n"
                    f"错误详情：{e}\n\n"
                    f"请检查 [设置 → AI 服务配置] 中的 API URL、API Key 和模型名称是否正确。"
                ),
            }

    def _format_context(self, context: dict) -> str:
        """
        格式化上下文信息为文本

        参数:
            context: 上下文字典

        返回:
            格式化后的文本
        """
        parts = []
        if "project_title" in context:
            parts.append(f"项目：{context['project_title']}")
        if "theme" in context:
            parts.append(f"主题：{context['theme']}")
        if "genre" in context:
            parts.append(f"风格：{context['genre']}")
        if "lyrics" in context:
            parts.append(f"已有歌词：\n{context['lyrics']}")
        if "score" in context:
            parts.append(f"已有简谱：\n{context['score']}")
        # 已确认的成果（由 Orchestrator 注入）
        if "confirmed_lyrics" in context:
            parts.append(f"【已确认歌词】\n{context['confirmed_lyrics']}")
        if "confirmed_score" in context:
            parts.append(f"【已确认简谱】\n{context['confirmed_score']}")
        if "confirmed_arrangement" in context:
            parts.append(f"【已确认编曲】\n{context['confirmed_arrangement']}")
        return "\n".join(parts)

    async def stream_process(
        self,
        user_input: str,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        流式处理用户输入，逐段返回响应

        Yields:
            {"agent": name, "delta": chunk}   — 每个文本片段
            {"agent": name, "response": text} — 最终完整文本
        """
        if not self._ai_router:
            yield {
                "agent": self.name,
                "response": (
                    "该功能暂不可用 —— AI 服务尚未配置。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加 LLM 服务商的 API 配置后再试。"
                ),
            }
            return

        llm = self._ai_router.get_llm_client()
        if not llm:
            yield {
                "agent": self.name,
                "response": (
                    "该功能暂不可用 —— 没有找到可用的 LLM 服务。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加并启用至少一个 LLM 服务商。"
                ),
            }
            return

        system_prompt = self.build_system_prompt()
        if context:
            ctx_str = self._format_context(context)
            system_prompt += f"\n\n当前上下文：\n{ctx_str}"

        full_text = ""
        try:
            async for chunk in llm.stream_generate(
                prompt=user_input,
                system_prompt=system_prompt,
            ):
                full_text += chunk
                yield {"agent": self.name, "delta": chunk}
            yield {"agent": self.name, "response": full_text}
        except Exception:
            # Fallback 到非流式
            try:
                response = await llm.generate(
                    prompt=user_input,
                    system_prompt=system_prompt,
                )
                yield {"agent": self.name, "response": response}
            except Exception as e2:
                logger.error("%s 流式处理失败: %s", self.name, e2)
                yield {
                    "agent": self.name,
                    "response": f"处理过程出错：{e2}\n请检查 AI 服务配置是否正确。",
                }

    async def invoke_skill(self, skill_name: str, input_data: dict) -> dict:
        """
        调用已分配的 Skill

        参数:
            skill_name: Skill 名称
            input_data: 输入数据

        返回:
            Skill 执行结果
        """
        if skill_name not in self.assigned_skills:
            raise ValueError(f"{self.name} 未被分配 Skill: {skill_name}")

        if not self._skill_registry:
            raise RuntimeError("Skill 注册表未初始化")

        skill = self._skill_registry.get(skill_name)
        if not skill:
            raise ValueError(f"Skill 未注册: {skill_name}")

        return skill.execute(input_data)

    # ------------------------------------------------------------------
    # Director 能力方法（供 agent_type=director 的 Agent 使用）
    # 从 MagicAgent 迁移至基类，确保从数据库加载后仍可调用
    # ------------------------------------------------------------------

    async def stream_review_work(
        self,
        agent_name: str,
        work_content: str,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        流式审核其他 Agent 的作品

        以音乐总监角色给出专业评价，最后询问用户是否满意。
        """
        type_names = {"Word": "作词", "Kiki": "作谱", "Cat": "编曲"}
        task_type = type_names.get(agent_name, "创作")

        system_prompt = self.build_system_prompt() + f"""

你现在需要以音乐总监的角色审核 {agent_name} 的{task_type}作品。

审核要点：
1. 整体质量评价（简要、具体）
2. 亮点和优势
3. 可以改进的地方（如有）
4. 最后询问用户是否满意，或者有什么修改意见

语气要求：专业、温暖，像一个可靠的音乐总监在和用户沟通。
回复长度：控制在 200 字以内，简洁有力。
"""

        prompt = f"请审核以下{task_type}作品：\n\n{work_content}"
        if context:
            ctx_str = self._format_context(context)
            if ctx_str:
                prompt = f"[项目上下文]\n{ctx_str}\n\n{prompt}"

        if not self._ai_router:
            yield {"agent": self.name, "response": "AI 服务尚未配置，无法进行审核。"}
            return

        llm = self._ai_router.get_llm_client("llm_lyrics")
        if not llm:
            llm = self._ai_router.get_llm_client()
        if not llm:
            yield {"agent": self.name, "response": "没有可用的 LLM 服务，无法审核。"}
            return

        full_text = ""
        try:
            async for chunk in llm.stream_generate(
                prompt=prompt, system_prompt=system_prompt, temperature=0.7,
            ):
                full_text += chunk
                yield {"agent": self.name, "delta": chunk}
            yield {"agent": self.name, "response": full_text}
        except Exception:
            try:
                response = await llm.generate(
                    prompt=prompt, system_prompt=system_prompt, temperature=0.7,
                )
                yield {"agent": self.name, "response": response}
            except Exception as e2:
                logger.error("%s 审核失败: %s", self.name, e2)
                yield {"agent": self.name, "response": f"审核过程出错：{e2}"}

    async def interpret_feedback(
        self,
        user_input: str,
        pending_work: dict[str, str],
        context: Optional[dict] = None,
    ) -> str:
        """
        解读用户反馈，将其转化为清晰的修改指令

        返回:
            修改指令文本，供原 Agent 参考执行
        """
        type_names = {"lyrics": "歌词", "score": "简谱", "arrangement": "编曲"}
        work_type_name = type_names.get(pending_work["type"], "作品")

        system_prompt = self.build_system_prompt() + f"""

你需要分析用户对{pending_work['agent']}的{work_type_name}的修改反馈。

要求：
1. 理解用户的核心诉求
2. 将模糊的反馈转化为具体、可执行的修改要求
3. 输出简洁明了的修改指令
4. 开头简短告知用户你已理解，正在安排修改

回复长度：控制在 150 字以内。
"""

        prompt = (
            f"用户对 {pending_work['agent']} 的{work_type_name}有以下反馈：\n\n"
            f"用户说：「{user_input}」\n\n"
            f"原作品概要：\n{pending_work['content'][:800]}"
        )

        if not self._ai_router:
            return user_input

        llm = self._ai_router.get_llm_client("llm_lyrics")
        if not llm:
            llm = self._ai_router.get_llm_client()
        if not llm:
            return user_input

        try:
            response = await llm.generate(
                prompt=prompt, system_prompt=system_prompt, temperature=0.7,
            )
            return response
        except Exception as e:
            logger.error("%s 反馈解读失败: %s", self.name, e)
            return user_input

    async def confirm_and_suggest_next(
        self,
        work_type: str,
        work_content: str,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        确认成果后总结要点并建议下一步操作
        """
        type_names = {"lyrics": "歌词", "score": "简谱", "arrangement": "编曲"}
        work_type_name = type_names.get(work_type, "作品")

        system_prompt = self.build_system_prompt() + f"""

{work_type_name}已经得到用户确认。请：
1. 简要总结确认的{work_type_name}要点（2-3句话）
2. 根据当前进度建议下一步操作

建议逻辑：
- 刚确认歌词 → 建议"作谱"（为歌词谱写旋律简谱）
- 刚确认简谱 → 建议"编曲"（设计编曲方案）
- 刚确认编曲 → 建议"导出"（导出完整作品）

语气：简洁、积极、引导性强。回复控制在 100 字以内。
"""

        prompt = f"已确认的{work_type_name}：\n{work_content[:500]}"
        if context:
            ctx_str = self._format_context(context)
            if ctx_str:
                prompt = f"[项目上下文]\n{ctx_str}\n\n{prompt}"

        if not self._ai_router:
            yield {
                "agent": self.name,
                "response": f"{work_type_name}已确认！请告诉我接下来想做什么。",
            }
            return

        llm = self._ai_router.get_llm_client("llm_lyrics")
        if not llm:
            llm = self._ai_router.get_llm_client()
        if not llm:
            yield {
                "agent": self.name,
                "response": f"{work_type_name}已确认！请告诉我接下来想做什么。",
            }
            return

        full_text = ""
        try:
            async for chunk in llm.stream_generate(
                prompt=prompt, system_prompt=system_prompt, temperature=0.7,
            ):
                full_text += chunk
                yield {"agent": self.name, "delta": chunk}
            yield {"agent": self.name, "response": full_text}
        except Exception:
            try:
                response = await llm.generate(
                    prompt=prompt, system_prompt=system_prompt, temperature=0.7,
                )
                yield {"agent": self.name, "response": response}
            except Exception:
                yield {
                    "agent": self.name,
                    "response": f"{work_type_name}已确认！请告诉我接下来想做什么。",
                }

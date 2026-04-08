# -*- coding: utf-8 -*-
"""
Agent 调度器 / 编排器

负责管理所有 Agent 的注册、任务分派和协作流程。
实现主从决策机制、输出顺序机制、修改优先级机制和多作谱协调。
支持从数据库动态加载用户自定义 Agent 配置。
"""

import logging
from typing import Any, AsyncGenerator, Optional

from agents.base_agent import (
    BaseAgent,
    AGENT_TYPE_DIRECTOR,
    AGENT_TYPE_LYRICIST,
    AGENT_TYPE_SCORER,
    AGENT_TYPE_ARRANGER,
)
from agents.magic import MagicAgent
from agents.word import WordAgent
from agents.kiki import KikiAgent
from agents.cat import CatAgent

# MCP 导入
from mcp.manager import MCPManager
from db.database import DatabaseManager

logger = logging.getLogger(__name__)

# Agent 类型 → 成果类型映射
_TYPE_WORK_MAP = {
    AGENT_TYPE_LYRICIST: "lyrics",
    AGENT_TYPE_SCORER: "score",
    AGENT_TYPE_ARRANGER: "arrangement",
}
# 成果类型 → 中文名称
_TYPE_NAMES = {"lyrics": "歌词", "score": "歌谱", "arrangement": "编曲"}

# 确认关键词
_CONFIRM_KEYWORDS = [
    "确认",
    "可以",
    "好的",
    "没问题",
    "OK",
    "ok",
    "Ok",
    "通过",
    "满意",
    "不错",
    "就这样",
    "行",
    "没意见",
    "yes",
    "Yes",
    "YES",
    "好",
    "可",
    "过",
    "确定",
    "嗯",
    "对",
    "行的",
]
# 跳过关键词
_SKIP_KEYWORDS = ["放弃", "跳过", "算了", "不要了", "取消"]

# ------------------------------------------------------------------
# 团队规则模板
# ------------------------------------------------------------------

_TEAM_RULES_TEMPLATE = """
## 团队协作规则

### 一、主从决策机制
- 决策权按优先级排序：{priority_chain}
- 优先级最高的 Agent 拥有最终方向决策权
- 各 Agent 在自身专业范围内有自主判断权
- 出现冲突时，由优先级最高的 Agent（{director_name}）仲裁
- 用户可通过 Agent 管理界面调整优先级来改变决策顺序

### 二、输出顺序机制
1. {director_name} 先定方向、确认需求
2. 作词与作谱可并行初稿，但需相互校对
3. 编曲在词曲主框架稳定后再进入
4. {director_name} 最后统一审核

### 三、修改优先级机制
当意见冲突时，默认优先级：
**用户需求 > 演唱/表达可行性 > 情绪准确性 > 风格统一 > 技术复杂度**

### 四、多作谱 Agent 协调机制
{multi_scorer_rules}

### 五、开会机制
- 项目启动：{director_name} 召集全体 Agent 明确需求方向
- 阶段交接：前一阶段 Agent 输出标准格式成果，后续 Agent 接收
- 争议处理：{director_name} 收集各方意见后裁决
- 审核反馈：各阶段成果须经 {director_name} 审核确认后方可进入下一阶段

### 六、交接格式
Agent 间传递成果采用统一格式：
- 成果类型（歌词/简谱/编曲）
- 成果内容
- 创作说明和要点
- 待确认/待修改项

### 七、冲突处理规则
1. 专业范围内冲突 → 相关 Agent 自行协商
2. 跨领域冲突 → {director_name} 仲裁
3. 用户明确指令 → 直接执行，无需仲裁
4. 紧急修改 → 用户需求优先

### 八、输出模板
- 歌词：[段落标记] + 歌词文本 + 押韵方案
- 简谱：调性/BPM/拍号 + 数字简谱 + 和弦标注
- 编曲：乐器配置 + 段落编配 + 动态层次 + 音色描述

### 九、当前团队成员
{agent_roster}
"""


class Orchestrator:
    """
    Agent 调度器

    职责：
    - 管理 Agent 注册和生命周期
    - 从数据库加载用户自定义 Agent 配置
    - 根据任务类型路由到合适的 Agent
    - 协调多 Agent 协作流程（创作 → 审核 → 用户确认）
    - 管理已确认成果，传递给下游 Agent
    - 实现主从决策、多作谱协调和冲突仲裁
    """

    def __init__(self, ai_router=None, db_manager=None, skill_registry=None):
        self.ai_router = ai_router
        self.db_manager = db_manager
        self.skill_registry = skill_registry

        # MCP 管理器
        self._mcp_manager: Optional[MCPManager] = None

        # Agent 注册表
        self._agents: dict[str, BaseAgent] = {}

        # 当前活跃的 Agent
        self._active_agent: Optional[str] = None

        # 会话级状态：已确认的成果
        self._confirmed_outputs: dict[str, Optional[str]] = {
            "lyrics": None,
            "score": None,
            "arrangement": None,
        }

        # 当前待审核/待确认的作品
        self._pending_work: Optional[dict[str, str]] = None

        # Director 询问轮次计数与上限
        self._director_inquiry_count: int = 0
        self._MAX_DIRECTOR_INQUIRIES: int = 10

        # Director 方案待确认状态
        self._direction_pending: Optional[dict[str, str]] = None

        # 团队规则文本（根据当前 Agent 配置动态生成）
        self._team_rules: str = ""

        # 初始化 Agent 团队
        self._init_agents()

    # ------------------------------------------------------------------
    # Agent 初始化
    # ------------------------------------------------------------------

    def _init_agents(self):
        """
        初始化 Agent 团队

        优先从数据库加载配置；数据库无数据时使用硬编码默认值并写入数据库。
        """
        loaded = self._load_agents_from_db()
        if not loaded:
            self._init_default_agents()
            self._save_agents_to_db()

        # 设置默认活跃 Agent（优先级最高的 director）
        director = self._get_director()
        self._active_agent = director.name if director else "Magic"

        # 生成团队规则
        self._rebuild_team_rules()
        logger.info("Agent 团队初始化完成: %s", list(self._agents.keys()))

    def _init_default_agents(self):
        """初始化硬编码的默认 Agent 团队"""
        default_agents = [
            MagicAgent(),
            WordAgent(),
            KikiAgent(),
            CatAgent(),
        ]
        for agent in default_agents:
            agent.set_dependencies(
                ai_router=self.ai_router,
                db_manager=self.db_manager,
                skill_registry=self.skill_registry,
            )
            self._agents[agent.name] = agent

    def _load_agents_from_db(self) -> bool:
        """
        从数据库加载 Agent 配置

        返回:
            是否成功加载了至少一个 Agent
        """
        if not self.db_manager:
            return False

        try:
            rows = self.db_manager.get_all_agents()
            if not rows:
                return False

            self._agents.clear()
            for row in rows:
                agent = BaseAgent.from_dict(row)
                agent.set_dependencies(
                    ai_router=self.ai_router,
                    db_manager=self.db_manager,
                    skill_registry=self.skill_registry,
                )
                self._agents[agent.name] = agent

            return len(self._agents) > 0
        except Exception as e:
            logger.warning("从数据库加载 Agent 失败: %s", e)
            return False

    def _save_agents_to_db(self):
        """将当前 Agent 配置保存到数据库"""
        if not self.db_manager:
            return
        try:
            agents_data = [a.to_dict() for a in self._agents.values()]
            self.db_manager.save_all_agents(agents_data)
        except Exception as e:
            logger.warning("保存 Agent 到数据库失败: %s", e)

    def reload_agents(self):
        """
        重新加载 Agent 配置（供 Agent 管理界面保存后调用）

        从数据库读取最新配置，重建 Agent 实例和团队规则。
        """
        loaded = self._load_agents_from_db()
        if loaded:
            director = self._get_director()
            self._active_agent = director.name if director else "Magic"
            self._rebuild_team_rules()
            logger.info("Agent 团队重载完成: %s", list(self._agents.keys()))

    # ------------------------------------------------------------------
    # 团队规则
    # ------------------------------------------------------------------

    def _rebuild_team_rules(self):
        """根据当前 Agent 配置生成团队协作规则"""
        # 按优先级排序
        sorted_agents = sorted(
            self._agents.values(),
            key=lambda a: a.decision_priority,
            reverse=True,
        )
        priority_chain = " > ".join(
            f"{a.name}({a.decision_priority})" for a in sorted_agents
        )

        director = self._get_director()
        director_name = director.name if director else "（无音乐总监）"

        # 生成详细的 Agent 花名册（含擅长项和能力）
        roster_lines = []
        for a in sorted_agents:
            status = "启用" if a.enabled else "禁用"
            strengths_str = "、".join(a.strengths) if a.strengths else ""
            skills_str = "、".join(a.assigned_skills) if a.assigned_skills else ""
            line = f"- {a.name}（{a.role}）| 优先级: {a.decision_priority} | {status}"
            if strengths_str:
                line += f"\n  擅长：{strengths_str}"
            if skills_str:
                line += f"\n  技能：{skills_str}"
            roster_lines.append(line)
        agent_roster = "\n".join(roster_lines)

        # 生成多作谱协调规则
        scorers = self._get_agents_by_type(AGENT_TYPE_SCORER)
        if len(scorers) > 1:
            lead = scorers[0]
            others = scorers[1:]
            others_info = "、".join(
                f"{s.name}（擅长：{'、'.join(s.strengths) if s.strengths else '通用'}）"
                for s in others
            )
            multi_scorer_rules = (
                f"当前有 {len(scorers)} 名作谱 Agent，启用多作谱协调：\n"
                f"- {director_name} 作谱前先确认演出类型及乐谱种类\n"
                f"- 单一乐谱需求 → {lead.name}（最高优先级）独立完成\n"
                f"- 多乐器谱需求 → 协调工作流：\n"
                f"  1. {lead.name} 负责制作总谱\n"
                f"  2. {others_info} 根据擅长项分配乐器，各自读取总谱制作分谱\n"
                f"  3. {lead.name} 审核所有分谱的一致性和协调性\n"
                f"  4. 争议由 {director_name} 仲裁"
            )
        elif len(scorers) == 1:
            multi_scorer_rules = (
                f"当前仅有 1 名作谱 Agent（{scorers[0].name}），"
                f"由其独立完成所有乐谱工作"
            )
        else:
            multi_scorer_rules = "当前无作谱 Agent，作谱功能不可用"

        self._team_rules = _TEAM_RULES_TEMPLATE.format(
            priority_chain=priority_chain,
            director_name=director_name,
            agent_roster=agent_roster,
            multi_scorer_rules=multi_scorer_rules,
        )

    def get_team_rules(self) -> str:
        """获取当前团队规则文本"""
        return self._team_rules

    # ------------------------------------------------------------------
    # Agent 查询辅助
    # ------------------------------------------------------------------

    def _get_director(self) -> Optional[BaseAgent]:
        """获取优先级最高的音乐总监 Agent"""
        directors = [
            a
            for a in self._agents.values()
            if a.agent_type == AGENT_TYPE_DIRECTOR and a.enabled
        ]
        if directors:
            return max(directors, key=lambda a: a.decision_priority)
        # fallback: 优先级最高的任意启用 Agent
        enabled = [a for a in self._agents.values() if a.enabled]
        return max(enabled, key=lambda a: a.decision_priority) if enabled else None

    def _get_agents_by_type(self, agent_type: str) -> list[BaseAgent]:
        """获取指定类型的所有启用 Agent，按优先级降序排列"""
        agents = [
            a for a in self._agents.values() if a.agent_type == agent_type and a.enabled
        ]
        return sorted(agents, key=lambda a: a.decision_priority, reverse=True)

    def _get_work_type(self, agent: BaseAgent) -> Optional[str]:
        """根据 Agent 类型获取成果类型"""
        return _TYPE_WORK_MAP.get(agent.agent_type)

    def register_agent(self, agent: BaseAgent):
        """注册新的 Agent"""
        agent.set_dependencies(
            ai_router=self.ai_router,
            db_manager=self.db_manager,
            skill_registry=self.skill_registry,
        )
        self._agents[agent.name] = agent
        self._rebuild_team_rules()
        logger.info("注册 Agent: %s (%s)", agent.name, agent.role)

    def get_agent(self, name: str) -> Optional[BaseAgent]:
        """获取指定名称的 Agent"""
        return self._agents.get(name)

    def list_agents(self) -> list[dict[str, Any]]:
        """获取所有 Agent 的信息列表"""
        return [
            {
                "name": a.name,
                "role": a.role,
                "enabled": a.enabled,
                "skills": a.assigned_skills,
                "agent_type": a.agent_type,
                "decision_priority": a.decision_priority,
            }
            for a in self._agents.values()
        ]

    # ------------------------------------------------------------------
    # 状态判断辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _is_confirmation(user_input: str) -> bool:
        """判断用户输入是否为确认"""
        text = user_input.strip()
        if len(text) <= 20:
            return any(kw in text for kw in _CONFIRM_KEYWORDS)
        return False

    @staticmethod
    def _is_skip(user_input: str) -> bool:
        """判断用户是否要跳过/放弃当前待确认作品"""
        return any(kw in user_input.strip() for kw in _SKIP_KEYWORDS)

    # ------------------------------------------------------------------
    # 上下文构建
    # ------------------------------------------------------------------

    def _build_context(self, project_id: Optional[str] = None) -> dict:
        """
        构建上下文信息，包含项目元数据、已确认成果和团队规则
        """
        context: dict[str, Any] = {}

        if project_id and self.db_manager:
            try:
                project = self.db_manager.get_project(project_id)
                if project:
                    context["project_title"] = project.get("title", "")
                    context["theme"] = project.get("theme", "")
                    params = self.db_manager.parse_json(
                        project.get("music_params", "{}"), {}
                    )
                    context["genre"] = params.get("genre", "")
            except Exception as e:
                logger.warning("获取项目上下文失败: %s", e)

        # 注入已确认成果
        for key, value in self._confirmed_outputs.items():
            if value:
                context[f"confirmed_{key}"] = value

        # 注入团队规则摘要
        context["team_rules"] = self._team_rules

        return context

    # ------------------------------------------------------------------
    # 用户输入处理
    # ------------------------------------------------------------------

    async def process_user_input(
        self,
        user_input: str,
        project_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """非流式处理用户输入（向后兼容）"""
        context = self._build_context(project_id)

        target_agent = self._route_to_agent(user_input)
        agent = self._agents.get(target_agent)
        if not agent or not agent.enabled:
            director = self._get_director()
            agent = director if director else None

        if not agent:
            return {
                "agent": "系统",
                "response": "没有可用的 Agent，请检查 Agent 配置。",
            }

        result = await agent.process(user_input, context)
        self._active_agent = result.get("agent", agent.name)
        return result

    async def stream_process_user_input(
        self,
        user_input: str,
        project_id: Optional[str] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        流式处理用户输入，支持多阶段 Agent 协作

        Yields:
            {"agent": name, "status": text}    — 状态提示
            {"agent": name, "delta": chunk}    — 流式文本片段
            {"agent": name, "response": text}  — Agent 完整响应
        """
        context = self._build_context(project_id)

        # Director 方案待确认时，优先处理
        if self._direction_pending:
            async for chunk in self._handle_direction_feedback(user_input, context):
                yield chunk
            return

        # 有待确认作品时，用户输入作为反馈处理
        if self._pending_work:
            async for chunk in self._handle_pending_feedback(user_input, context):
                yield chunk
            return

        # 正常路由
        target_agent_name = self._route_to_agent(user_input)
        agent = self._agents.get(target_agent_name)
        if not agent or not agent.enabled:
            director = self._get_director()
            agent = director if director else None

        if not agent:
            yield {
                "agent": "系统",
                "response": "没有可用的 Agent，请检查 Agent 配置。",
            }
            return

        work_type = self._get_work_type(agent)
        if work_type:
            # 多作谱协调：多个 scorer + 多乐器谱需求
            if (
                work_type == "score"
                and self._is_multi_scorer_request(user_input)
                and len(self._get_agents_by_type(AGENT_TYPE_SCORER)) > 1
            ):
                async for chunk in self._multi_scorer_flow(user_input, context):
                    yield chunk
            else:
                # 常规任务 Agent 工作流
                async for chunk in self._task_agent_flow(
                    agent, work_type, user_input, context
                ):
                    yield chunk
        else:
            # Director 正常对话（带询问次数上限）
            self._director_inquiry_count += 1

            if self._director_inquiry_count >= self._MAX_DIRECTOR_INQUIRIES:
                # 达到询问上限，要求 Director 整理完整方案
                plan_prompt = (
                    f"你已经和用户沟通了{self._director_inquiry_count}轮。"
                    f"现在请根据之前所有的沟通内容，整理出一份完整的创作方案，"
                    f"包括：主题、风格、情绪、曲式结构、参考作品等要素。"
                    f"请直接给出方案，让用户确认。\n\n"
                    f"用户最新输入：{user_input}"
                )
                plan_content = ""
                async for chunk in agent.stream_process(plan_prompt, context):
                    if "response" in chunk:
                        self._active_agent = chunk.get("agent", agent.name)
                        plan_content = chunk.get("response", "")
                    yield chunk

                self._direction_pending = {"content": plan_content}
                yield {
                    "agent": agent.name,
                    "status": (
                        "已达到沟通上限，方案已整理完成。"
                        "请确认是否满意，满意后将自动开始作词。"
                    ),
                }
            else:
                async for chunk in agent.stream_process(user_input, context):
                    if "response" in chunk:
                        self._active_agent = chunk.get("agent", agent.name)
                    yield chunk

    # ------------------------------------------------------------------
    # 核心协作流程
    # ------------------------------------------------------------------

    async def _task_agent_flow(
        self,
        agent: BaseAgent,
        work_type: str,
        user_input: str,
        context: dict,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        任务 Agent 工作流：创作 → 审核 → 等待用户确认
        """
        director = self._get_director()
        director_name = director.name if director else "系统"

        # 1. 状态：派发任务
        yield {
            "agent": director_name,
            "status": f"{director_name} 已将任务派发给 {agent.name}（{agent.role}）",
        }

        # 2. Agent 流式创作
        work_content = ""
        async for chunk in agent.stream_process(user_input, context):
            if "response" in chunk:
                work_content = chunk.get(work_type, chunk.get("response", ""))
            yield chunk

        # 3. 存入待确认
        self._pending_work = {
            "agent": agent.name,
            "type": work_type,
            "content": work_content,
        }

        # 4. Director 审核
        if director:
            yield {"agent": director_name, "status": f"{director_name} 正在审核作品..."}
            async for chunk in director.stream_review_work(
                agent.name, work_content, context
            ):
                yield chunk

    async def _handle_direction_feedback(
        self, user_input: str, context: dict
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理用户对 Director 创作方案的反馈"""
        director = self._get_director()
        director_name = director.name if director else "系统"

        # --- 确认方案 → 自动开始作词 ---
        if self._is_confirmation(user_input):
            plan_content = self._direction_pending["content"]
            self._direction_pending = None
            self._director_inquiry_count = 0

            yield {
                "agent": director_name,
                "status": "创作方向已确认，正在自动开始作词...",
            }

            lyricists = self._get_agents_by_type(AGENT_TYPE_LYRICIST)
            if lyricists:
                lyricist = lyricists[0]
                lyrics_prompt = f"请根据以下创作方案开始作词：\n\n{plan_content}"
                async for chunk in self._task_agent_flow(
                    lyricist, "lyrics", lyrics_prompt, context
                ):
                    yield chunk
            else:
                yield {
                    "agent": director_name,
                    "response": "没有可用的作词 Agent，请在设置中检查 Agent 配置。",
                }
            return

        # --- 跳过 ---
        if self._is_skip(user_input):
            self._direction_pending = None
            self._director_inquiry_count = 0
            yield {"agent": director_name, "status": "已取消当前方案"}
            if director:
                async for chunk in director.stream_process(
                    "用户取消了当前方案，请简要询问用户接下来想做什么。",
                    context,
                ):
                    yield chunk
            return

        # --- 用户不满意，重置计数继续沟通 ---
        self._direction_pending = None
        self._director_inquiry_count = 0

        if director:
            yield {"agent": director_name, "status": "了解，继续沟通你的需求..."}
            async for chunk in director.stream_process(user_input, context):
                if "response" in chunk:
                    self._active_agent = chunk.get("agent", director.name)
                yield chunk
            self._director_inquiry_count = 1

    async def _handle_pending_feedback(
        self, user_input: str, context: dict
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理用户对待确认作品的反馈"""
        director = self._get_director()

        # --- 跳过 ---
        if self._is_skip(user_input):
            self._pending_work = None
            yield {
                "agent": director.name if director else "系统",
                "status": "已跳过当前作品",
            }
            if director:
                async for chunk in director.stream_process(
                    "用户跳过了当前作品，请简要询问用户接下来想做什么。",
                    context,
                ):
                    yield chunk
            return

        # --- 确认 ---
        if self._is_confirmation(user_input):
            work_type = self._pending_work["type"]
            work_content = self._pending_work["content"]
            self._confirmed_outputs[work_type] = work_content
            self._pending_work = None

            type_name = _TYPE_NAMES.get(work_type, work_type)
            director_name = director.name if director else "系统"
            yield {"agent": director_name, "status": f"{type_name} 已确认"}

            # 将已确认内容发送给 UI 面板显示
            confirm_chunk: dict[str, Any] = {"agent": director_name}
            if work_type == "lyrics":
                confirm_chunk["lyrics"] = work_content
                confirm_chunk["response"] = f"{type_name}已确认！正在自动开始作谱..."
            elif work_type == "score":
                confirm_chunk["score"] = work_content
                confirm_chunk["response"] = f"{type_name}已确认！"
            else:
                confirm_chunk["response"] = f"{type_name}已确认！"
            yield confirm_chunk

            # 歌词确认后自动开始作谱
            if work_type == "lyrics":
                scorers = self._get_agents_by_type(AGENT_TYPE_SCORER)
                if scorers:
                    scorer = scorers[0]
                    yield {
                        "agent": director_name,
                        "status": f"歌词已确认，正在自动派发作谱任务给 {scorer.name}...",
                    }
                    score_prompt = f"请根据以下已确认的歌词开始作谱：\n\n{work_content}"
                    async for chunk in self._task_agent_flow(
                        scorer, "score", score_prompt, context
                    ):
                        yield chunk
                elif director:
                    async for chunk in director.confirm_and_suggest_next(
                        work_type, work_content, context
                    ):
                        yield chunk
            elif director:
                async for chunk in director.confirm_and_suggest_next(
                    work_type, work_content, context
                ):
                    yield chunk
            return

        # --- 修改意见 ---
        original_agent_name = self._pending_work["agent"]
        original_agent = self._agents.get(original_agent_name)

        if not director or not original_agent:
            yield {"agent": "系统", "response": "Agent 不可用，请检查配置。"}
            return

        work_type = self._pending_work["type"]
        type_name = _TYPE_NAMES.get(work_type, "")

        # Director 解读用户反馈
        yield {"agent": director.name, "status": f"{director.name} 正在理解你的反馈..."}
        instruction = await director.interpret_feedback(
            user_input, self._pending_work, context
        )
        yield {"agent": director.name, "response": instruction}

        # Agent 根据修改意见重新创作
        yield {
            "agent": original_agent_name,
            "status": f"{original_agent_name} 正在根据反馈修改{type_name}...",
        }
        revision_prompt = (
            f"请根据以下修改意见修改你的作品：\n\n"
            f"【修改要求】\n{instruction}\n\n"
            f"【原作品】\n{self._pending_work['content']}"
        )

        work_content = ""
        async for chunk in original_agent.stream_process(revision_prompt, context):
            if "response" in chunk:
                work_content = chunk.get(work_type, chunk.get("response", ""))
            yield chunk

        # 更新 pending work
        self._pending_work["content"] = work_content

        # Director 审核修改后的作品
        yield {
            "agent": director.name,
            "status": f"{director.name} 正在审核修改后的作品...",
        }
        async for chunk in director.stream_review_work(
            original_agent_name, work_content, context
        ):
            yield chunk

    # ------------------------------------------------------------------
    # 多作谱 Agent 协调工作流
    # ------------------------------------------------------------------

    async def _multi_scorer_flow(
        self,
        user_input: str,
        context: dict,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        多名作谱 Agent 协调工作流

        流程：
        1. Director 确认演出类型和所需乐谱种类
        2. 如只需单一乐谱 → 最高优先级 scorer 独立完成
        3. 如需多种乐器谱且有多个 scorer：
           a. 最高优先级 scorer 制作总谱
           b. 其他 scorer 根据擅长项分配乐器，各自制作乐器谱
           c. 最高优先级 scorer 审核所有乐器谱
           d. 争议由 Director 仲裁
        """
        scorers = self._get_agents_by_type(AGENT_TYPE_SCORER)
        director = self._get_director()
        director_name = director.name if director else "系统"

        if len(scorers) <= 1:
            # 只有一个 scorer，走常规流程
            agent = scorers[0] if scorers else None
            if agent:
                async for chunk in self._task_agent_flow(
                    agent, "score", user_input, context
                ):
                    yield chunk
            return

        # 多个 scorer 可用 — 进入多作谱协调流程
        lead_scorer = scorers[0]  # 优先级最高的作为总谱负责人
        other_scorers = scorers[1:]

        # 1. Director 说明协调安排
        roster_info = (
            f"总谱负责人：{lead_scorer.name}（优先级 {lead_scorer.decision_priority}）"
        )
        for s in other_scorers:
            strengths_str = "、".join(s.strengths) if s.strengths else "通用"
            roster_info += f"\n分谱成员：{s.name}（擅长：{strengths_str}）"

        yield {
            "agent": director_name,
            "status": (
                f"{director_name} 检测到 {len(scorers)} 名作谱 Agent 可用，"
                f"启动多作谱协调流程"
            ),
        }
        yield {
            "agent": director_name,
            "response": (
                f"当前作谱团队配置：\n{roster_info}\n\n"
                f"由 {lead_scorer.name} 先完成总谱，其他成员根据各自擅长项制作分谱。"
            ),
        }

        # 2. Lead scorer 制作总谱
        yield {
            "agent": director_name,
            "status": f"{director_name} 派发总谱任务给 {lead_scorer.name}",
        }

        master_score = ""
        total_prompt = (
            f"请为以下需求创作总谱（包含主旋律、和弦、曲式结构）：\n\n{user_input}"
        )
        async for chunk in lead_scorer.stream_process(total_prompt, context):
            if "response" in chunk:
                master_score = chunk.get("score", chunk.get("response", ""))
            yield chunk

        if not master_score:
            yield {"agent": director_name, "response": "总谱生成失败，请检查 AI 配置。"}
            return

        # 3. 其他 scorer 各自制作乐器分谱
        instrument_scores: dict[str, str] = {}
        for scorer in other_scorers:
            strengths_str = (
                "、".join(scorer.strengths) if scorer.strengths else "乐器编配"
            )
            yield {
                "agent": director_name,
                "status": f"{scorer.name} 正在根据总谱制作分谱（擅长：{strengths_str}）",
            }

            part_prompt = (
                f"以下是总谱，请根据你的专长（{strengths_str}）制作对应的乐器分谱：\n\n"
                f"【总谱】\n{master_score}\n\n"
                f"【原始需求】\n{user_input}"
            )
            part_content = ""
            async for chunk in scorer.stream_process(part_prompt, context):
                if "response" in chunk:
                    part_content = chunk.get("score", chunk.get("response", ""))
                yield chunk
            instrument_scores[scorer.name] = part_content

        # 4. Lead scorer 审核所有分谱
        yield {
            "agent": lead_scorer.name,
            "status": f"{lead_scorer.name} 正在审核所有乐器分谱...",
        }

        review_parts = []
        for name, content in instrument_scores.items():
            review_parts.append(f"【{name} 的分谱】\n{content}")
        all_parts_text = "\n\n".join(review_parts)

        review_prompt = (
            f"请审核以下乐器分谱是否与总谱协调一致：\n\n"
            f"【总谱】\n{master_score}\n\n{all_parts_text}\n\n"
            f"如有问题请指出，如无问题请确认通过。"
        )
        review_result = ""
        async for chunk in lead_scorer.stream_process(review_prompt, context):
            if "response" in chunk:
                review_result = chunk.get("response", "")
            yield chunk

        # 5. 汇总所有谱面作为待确认成果
        combined_score = f"【总谱 by {lead_scorer.name}】\n{master_score}\n\n"
        for name, content in instrument_scores.items():
            combined_score += f"【{name} 分谱】\n{content}\n\n"
        combined_score += f"【审核意见 by {lead_scorer.name}】\n{review_result}"

        self._pending_work = {
            "agent": lead_scorer.name,
            "type": "score",
            "content": combined_score,
        }

        # 6. Director 最终审核
        if director:
            yield {
                "agent": director_name,
                "status": f"{director_name} 正在进行最终审核...",
            }
            async for chunk in director.stream_review_work(
                lead_scorer.name, combined_score, context
            ):
                yield chunk

    # ------------------------------------------------------------------
    # 路由逻辑
    # ------------------------------------------------------------------

    def _route_to_agent(self, user_input: str) -> str:
        """
        根据用户输入分析应该路由到哪个 Agent

        路由规则按 Agent 类型匹配关键词，
        同类型有多个 Agent 时选优先级最高的。
        """
        input_lower = user_input.lower()

        # 作词关键词
        lyrics_keywords = ["写歌词", "作词", "写词", "歌词", "填词", "改词"]
        if any(kw in input_lower for kw in lyrics_keywords):
            agents = self._get_agents_by_type(AGENT_TYPE_LYRICIST)
            if agents:
                return agents[0].name

        # 作谱关键词
        score_keywords = [
            "简谱",
            "作谱",
            "旋律",
            "谱曲",
            "写谱",
            "编谱",
            "和弦",
            "五线谱",
            "乐谱",
            "总谱",
            "吉他谱",
        ]
        if any(kw in input_lower for kw in score_keywords):
            agents = self._get_agents_by_type(AGENT_TYPE_SCORER)
            if agents:
                return agents[0].name

        # 编曲关键词
        arrangement_keywords = [
            "编曲",
            "配器",
            "编配",
            "音色",
            "制作",
            "混音",
        ]
        if any(kw in input_lower for kw in arrangement_keywords):
            agents = self._get_agents_by_type(AGENT_TYPE_ARRANGER)
            if agents:
                return agents[0].name

        # 默认由 Director 处理
        director = self._get_director()
        return director.name if director else "Magic"

    def _is_multi_scorer_request(self, user_input: str) -> bool:
        """判断用户输入是否涉及多乐器谱（需要多作谱 Agent 协调）"""
        multi_keywords = [
            "总谱",
            "分谱",
            "乐器谱",
            "吉他谱",
            "钢琴谱",
            "贝斯谱",
            "鼓谱",
            "弦乐谱",
            "管乐谱",
            "多个乐器",
            "各乐器",
            "全部乐谱",
            "所有乐谱",
            "编制",
        ]
        return any(kw in user_input for kw in multi_keywords)

    def init_mcp(self) -> None:
        try:
            if self.db_manager is None:
                self.db_manager = DatabaseManager()
            self._mcp_manager = MCPManager(self.db_manager)
            logger.info("MCP 管理器初始化成功")
        except Exception as e:
            logger.error("MCP 管理器初始化失败: %s", e)
            self._mcp_manager = None

    async def start_mcp_clients(self) -> None:
        if self._mcp_manager is None:
            return

        configs = self._mcp_manager.load_enabled_configs()
        for config in configs:
            try:
                await self._mcp_manager.start_client(config)
            except Exception as e:
                logger.error("启动 MCP '%s' 失败: %s", config.name, e)

    async def stop_mcp_clients(self) -> None:
        if self._mcp_manager is None:
            return

        await self._mcp_manager.stop_all_clients()

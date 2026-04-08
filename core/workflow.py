# -*- coding: utf-8 -*-
"""
创作工作流引擎 (core/workflow.py)

本模块实现 MagicMusic 的核心创作工作流状态机，管理一首歌曲从
灵感到成品的完整创作流程。

工作流五阶段：
    1. 需求理解 (requirement)   — Magic 收集用户需求，明确主题/风格/场景
    2. 歌词创作 (lyrics)        — Word 负责歌词创作
    3. 旋律谱面 (score)         — Kiki 负责旋律与简谱设计
    4. 编曲落地 (arrangement)   — Cat 负责编曲制作
    5. 总审修改 (review)        — Magic 最终审核，确认交付版本

WorkflowEngine 通过状态机模型管理流程推进，每个阶段有明确的
进入条件和产出物，流程可以回退到前序阶段进行修改。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from core.music_params import MusicParams

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
# 工作流阶段枚举
# ═══════════════════════════════════════════════════════════════════════════
class WorkflowStage(str, Enum):
    """
    创作工作流阶段枚举

    使用 str 混入使其可以直接序列化为字符串，便于存储和显示。
    各阶段按创作流程顺序排列。
    """

    # 初始状态——工作流尚未开始
    IDLE = "idle"

    # 阶段 1：需求理解 —— Magic 与用户沟通，确定创作方向
    REQUIREMENT = "requirement"

    # 阶段 2：歌词创作 —— Word 基于需求进行歌词创作
    LYRICS = "lyrics"

    # 阶段 3：旋律谱面 —— Kiki 根据歌词设计旋律和简谱
    SCORE = "score"

    # 阶段 4：编曲落地 —— Cat 根据词曲进行编曲制作
    ARRANGEMENT = "arrangement"

    # 阶段 5：总审修改 —— Magic 审核全部产出，确认终版
    REVIEW = "review"

    # 终态——创作完成
    COMPLETED = "completed"


# ---------------------------------------------------------------------------
# 合法的阶段流转路径
# ---------------------------------------------------------------------------
# 定义从每个阶段可以合法转移到哪些阶段
# 支持前进和有限的回退（例如从 score 回退到 lyrics 修改歌词）
_VALID_TRANSITIONS: dict[WorkflowStage, set[WorkflowStage]] = {
    WorkflowStage.IDLE:         {WorkflowStage.REQUIREMENT},
    WorkflowStage.REQUIREMENT:  {WorkflowStage.LYRICS},
    WorkflowStage.LYRICS:       {WorkflowStage.SCORE, WorkflowStage.REQUIREMENT},
    WorkflowStage.SCORE:        {WorkflowStage.ARRANGEMENT, WorkflowStage.LYRICS},
    WorkflowStage.ARRANGEMENT:  {WorkflowStage.REVIEW, WorkflowStage.SCORE},
    WorkflowStage.REVIEW:       {WorkflowStage.COMPLETED, WorkflowStage.LYRICS, WorkflowStage.SCORE, WorkflowStage.ARRANGEMENT},
    WorkflowStage.COMPLETED:    set(),  # 终态，不可再转移
}


# ═══════════════════════════════════════════════════════════════════════════
# 阶段产出数据类
# ═══════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class StageResult:
    """
    某个阶段的产出结果（不可变）

    Attributes:
        stage:       所属阶段
        data:        该阶段的产出数据（内容因阶段而异）
        agent_name:  执行该阶段的 Agent 名称
        created_at:  创建时间（ISO 格式字符串）
        version:     版本号（同一阶段可能多次修改）
    """

    stage: WorkflowStage
    data: dict[str, Any]
    agent_name: str = ""
    created_at: str = ""
    version: int = 1

    def __post_init__(self) -> None:
        """如果未提供创建时间，自动填入当前时间。"""
        if not self.created_at:
            # frozen=True 时需要用 object.__setattr__ 来设置
            object.__setattr__(self, "created_at", datetime.now().isoformat())


# ═══════════════════════════════════════════════════════════════════════════
# 工作流上下文
# ═══════════════════════════════════════════════════════════════════════════
@dataclass
class WorkflowContext:
    """
    工作流上下文，保存一次完整创作流程中的所有状态与产出。

    Attributes:
        project_id:    项目 ID（对应数据库中的 project）
        current_stage: 当前所处阶段
        music_params:  音乐参数（在需求理解阶段确定）
        results:       各阶段的产出结果列表
        history:       阶段流转历史记录
        metadata:      自由扩展的元数据字典
    """

    project_id: str = ""
    current_stage: WorkflowStage = WorkflowStage.IDLE
    music_params: MusicParams = field(default_factory=MusicParams)
    results: list[StageResult] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def get_latest_result(self, stage: WorkflowStage) -> StageResult | None:
        """
        获取指定阶段的最新产出结果。

        按版本号倒序查找，返回最新版本。

        Args:
            stage: 目标阶段

        Returns:
            该阶段的最新 StageResult，若无则返回 None
        """
        stage_results = [r for r in self.results if r.stage == stage]
        if not stage_results:
            return None
        # 按版本号降序排列，取最新的
        return max(stage_results, key=lambda r: r.version)


# ═══════════════════════════════════════════════════════════════════════════
# WorkflowEngine 工作流引擎
# ═══════════════════════════════════════════════════════════════════════════
class WorkflowEngine:
    """
    创作工作流引擎

    管理创作流程的状态机，负责：
    - 启动和初始化工作流
    - 推进到下一阶段
    - 回退到前序阶段
    - 记录阶段产出
    - 通过 Orchestrator 调度对应的 Agent 执行任务

    使用方式：
        engine = WorkflowEngine()
        engine.start_workflow("project_001")
        engine.advance({"theme": "旅行", "mood": "自由"})
        print(engine.get_current_stage())  # "lyrics"
    """

    def __init__(self, orchestrator: Any | None = None) -> None:
        """
        初始化工作流引擎。

        Args:
            orchestrator: Agent 调度器实例（agents.orchestrator.Orchestrator）。
                         为 None 时引擎仅管理状态，不会自动调度 Agent。
                         这在测试和离线模式下非常有用。
        """
        self._orchestrator = orchestrator
        # 活跃的工作流上下文，键为 project_id
        self._contexts: dict[str, WorkflowContext] = {}
        # 当前活跃的 project_id
        self._active_project_id: str = ""

    # ------------------------------------------------------------------
    # 属性访问
    # ------------------------------------------------------------------
    @property
    def active_context(self) -> WorkflowContext | None:
        """获取当前活跃项目的工作流上下文。"""
        if self._active_project_id:
            return self._contexts.get(self._active_project_id)
        return None

    # ------------------------------------------------------------------
    # 启动工作流
    # ------------------------------------------------------------------
    def start_workflow(self, project_id: str, music_params: MusicParams | None = None) -> WorkflowContext:
        """
        启动一个新的创作工作流。

        为指定项目创建新的工作流上下文，并将状态设置为"需求理解"阶段。
        如果该项目已有活跃的工作流，将重新初始化（旧数据会被覆盖）。

        Args:
            project_id:   项目唯一标识符
            music_params: 预设的音乐参数（可选，通常在需求理解阶段逐步确定）

        Returns:
            新创建的 WorkflowContext 实例
        """
        if project_id in self._contexts:
            logger.warning("项目 %s 已有活跃工作流，将重新初始化", project_id)

        context = WorkflowContext(
            project_id=project_id,
            current_stage=WorkflowStage.REQUIREMENT,
            music_params=music_params or MusicParams(),
        )

        # 记录流转历史
        context.history.append({
            "from": WorkflowStage.IDLE.value,
            "to": WorkflowStage.REQUIREMENT.value,
            "timestamp": datetime.now().isoformat(),
            "reason": "工作流启动",
        })

        self._contexts[project_id] = context
        self._active_project_id = project_id

        logger.info("项目 %s 工作流已启动，当前阶段：需求理解", project_id)
        return context

    # ------------------------------------------------------------------
    # 推进阶段
    # ------------------------------------------------------------------
    def advance(self, step_data: dict[str, Any] | None = None) -> WorkflowContext:
        """
        将当前工作流推进到下一个阶段。

        根据当前阶段自动确定下一个阶段（按标准流程前进），
        并将 step_data 作为当前阶段的产出记录下来。

        推进前会通过 Orchestrator 调度对应的 Agent 执行下一阶段任务。

        Args:
            step_data: 当前阶段的产出数据，将被封装为 StageResult 保存。
                       内容因阶段而异：
                       - requirement: {"theme": ..., "mood": ..., "references": ...}
                       - lyrics:      {"lyrics_text": ..., "hook_line": ...}
                       - score:       {"score_text": ..., "key": ..., "bpm": ...}
                       - arrangement: {"audio_data": ..., "instruments": ...}
                       - review:      {"approved": True/False, "comments": ...}

        Returns:
            更新后的 WorkflowContext

        Raises:
            RuntimeError: 没有活跃的工作流
            ValueError:   当前阶段无法前进（已是终态）
        """
        context = self._get_active_context_or_raise()

        # 确定下一个阶段（标准前进方向）
        next_stage = self._get_next_stage(context.current_stage)
        if next_stage is None:
            raise ValueError(
                f"工作流已处于终态 ({context.current_stage.value})，无法继续推进"
            )

        # 记录当前阶段的产出
        if step_data is not None:
            self._record_result(context, context.current_stage, step_data)

        # 更新音乐参数（需求理解阶段的产出中可能包含参数）
        if context.current_stage == WorkflowStage.REQUIREMENT and step_data:
            context.music_params = self._extract_music_params(step_data, context.music_params)

        # 执行阶段转移
        self._transition(context, next_stage, reason="标准流程推进")

        # 通过 Orchestrator 调度下一阶段对应的 Agent
        self._dispatch_agent(context)

        return context

    # ------------------------------------------------------------------
    # 回退到指定阶段
    # ------------------------------------------------------------------
    def go_back(self, target_stage: WorkflowStage, reason: str = "") -> WorkflowContext:
        """
        将工作流回退到指定的前序阶段。

        用于用户对某个阶段的产出不满意，需要回到前面修改的场景。
        不是所有阶段都可以回退到任意阶段，需要满足合法转移条件。

        Args:
            target_stage: 目标阶段
            reason:       回退原因说明

        Returns:
            更新后的 WorkflowContext

        Raises:
            RuntimeError: 没有活跃的工作流
            ValueError:   不合法的回退目标
        """
        context = self._get_active_context_or_raise()

        # 验证转移合法性
        valid_targets = _VALID_TRANSITIONS.get(context.current_stage, set())
        if target_stage not in valid_targets:
            raise ValueError(
                f"无法从 {context.current_stage.value} 回退到 {target_stage.value}，"
                f"合法目标: {[s.value for s in valid_targets]}"
            )

        self._transition(context, target_stage, reason=reason or "用户要求回退修改")
        self._dispatch_agent(context)

        return context

    # ------------------------------------------------------------------
    # 查询当前阶段
    # ------------------------------------------------------------------
    def get_current_stage(self) -> str:
        """
        获取当前活跃项目的工作流阶段名称。

        Returns:
            阶段名称字符串（如 "requirement", "lyrics" 等），
            若没有活跃工作流则返回 "idle"
        """
        context = self.active_context
        if context is None:
            return WorkflowStage.IDLE.value
        return context.current_stage.value

    # ------------------------------------------------------------------
    # 获取工作流上下文
    # ------------------------------------------------------------------
    def get_context(self, project_id: str | None = None) -> WorkflowContext | None:
        """
        获取指定项目的工作流上下文。

        Args:
            project_id: 项目 ID，为 None 时返回当前活跃项目的上下文

        Returns:
            WorkflowContext 实例，若项目不存在则返回 None
        """
        pid = project_id or self._active_project_id
        return self._contexts.get(pid)

    # ------------------------------------------------------------------
    # 切换活跃项目
    # ------------------------------------------------------------------
    def switch_project(self, project_id: str) -> WorkflowContext | None:
        """
        切换当前活跃的项目。

        Args:
            project_id: 要切换到的项目 ID

        Returns:
            切换后的 WorkflowContext，若项目不存在则返回 None
        """
        if project_id in self._contexts:
            self._active_project_id = project_id
            logger.info("已切换到项目 %s", project_id)
            return self._contexts[project_id]
        logger.warning("项目 %s 不存在，无法切换", project_id)
        return None

    # ------------------------------------------------------------------
    # 判断工作流是否完成
    # ------------------------------------------------------------------
    def is_completed(self, project_id: str | None = None) -> bool:
        """
        判断指定项目的工作流是否已完成。

        Args:
            project_id: 项目 ID，为 None 时检查当前活跃项目

        Returns:
            True 表示已完成
        """
        ctx = self.get_context(project_id)
        if ctx is None:
            return False
        return ctx.current_stage == WorkflowStage.COMPLETED

    # ------------------------------------------------------------------
    # 获取阶段对应的 Agent 名称
    # ------------------------------------------------------------------
    @staticmethod
    def get_stage_agent(stage: WorkflowStage) -> str:
        """
        获取指定阶段对应的主负责 Agent 名称。

        Args:
            stage: 工作流阶段

        Returns:
            Agent 名称（如 "Magic", "Word", "Kiki", "Cat"）
        """
        stage_agent_map: dict[WorkflowStage, str] = {
            WorkflowStage.REQUIREMENT: "Magic",
            WorkflowStage.LYRICS:      "Word",
            WorkflowStage.SCORE:       "Kiki",
            WorkflowStage.ARRANGEMENT: "Cat",
            WorkflowStage.REVIEW:      "Magic",
        }
        return stage_agent_map.get(stage, "")

    # ══════════════════════════════════════════════════════════════════════
    # 内部方法
    # ══════════════════════════════════════════════════════════════════════

    def _get_active_context_or_raise(self) -> WorkflowContext:
        """获取当前活跃上下文，不存在时抛出异常。"""
        context = self.active_context
        if context is None:
            raise RuntimeError(
                "没有活跃的工作流，请先调用 start_workflow() 启动"
            )
        return context

    @staticmethod
    def _get_next_stage(current: WorkflowStage) -> WorkflowStage | None:
        """
        根据当前阶段获取标准流程的下一个阶段。

        按照 需求理解 → 歌词 → 谱面 → 编曲 → 审核 → 完成 的顺序。

        Args:
            current: 当前阶段

        Returns:
            下一个阶段，若已是终态则返回 None
        """
        forward_order: dict[WorkflowStage, WorkflowStage] = {
            WorkflowStage.IDLE:         WorkflowStage.REQUIREMENT,
            WorkflowStage.REQUIREMENT:  WorkflowStage.LYRICS,
            WorkflowStage.LYRICS:       WorkflowStage.SCORE,
            WorkflowStage.SCORE:        WorkflowStage.ARRANGEMENT,
            WorkflowStage.ARRANGEMENT:  WorkflowStage.REVIEW,
            WorkflowStage.REVIEW:       WorkflowStage.COMPLETED,
        }
        return forward_order.get(current)

    @staticmethod
    def _record_result(
        context: WorkflowContext,
        stage: WorkflowStage,
        data: dict[str, Any],
    ) -> StageResult:
        """
        为指定阶段记录一条产出结果。

        自动计算版本号（同阶段已有结果则版本+1）。

        Args:
            context: 工作流上下文
            stage:   所属阶段
            data:    产出数据

        Returns:
            新创建的 StageResult
        """
        # 计算版本号
        existing_versions = [
            r.version for r in context.results if r.stage == stage
        ]
        new_version = max(existing_versions, default=0) + 1

        result = StageResult(
            stage=stage,
            data=dict(data),  # 创建数据副本，避免外部修改
            agent_name=WorkflowEngine.get_stage_agent(stage),
            version=new_version,
        )

        context.results.append(result)
        logger.info(
            "项目 %s 阶段 %s 产出已记录（版本 %d）",
            context.project_id, stage.value, new_version,
        )
        return result

    @staticmethod
    def _transition(
        context: WorkflowContext,
        target: WorkflowStage,
        reason: str = "",
    ) -> None:
        """
        执行阶段转移，更新上下文并记录历史。

        Args:
            context: 工作流上下文
            target:  目标阶段
            reason:  转移原因
        """
        from_stage = context.current_stage
        context.current_stage = target

        context.history.append({
            "from": from_stage.value,
            "to": target.value,
            "timestamp": datetime.now().isoformat(),
            "reason": reason,
        })

        logger.info(
            "项目 %s 阶段转移: %s → %s (原因: %s)",
            context.project_id, from_stage.value, target.value, reason,
        )

    def _dispatch_agent(self, context: WorkflowContext) -> None:
        """
        通过 Orchestrator 调度当前阶段对应的 Agent。

        如果未配置 Orchestrator（例如测试模式），则跳过调度。

        Args:
            context: 工作流上下文
        """
        if self._orchestrator is None:
            logger.debug("未配置 Orchestrator，跳过 Agent 调度")
            return

        agent_name = self.get_stage_agent(context.current_stage)
        if not agent_name:
            logger.debug("阶段 %s 无对应 Agent，跳过调度", context.current_stage.value)
            return

        try:
            # 调用 Orchestrator 的 dispatch 方法，将任务派发给指定 Agent
            # Orchestrator 接口：dispatch(agent_name, context_data) -> Any
            self._orchestrator.dispatch(
                agent_name=agent_name,
                context_data={
                    "project_id": context.project_id,
                    "stage": context.current_stage.value,
                    "music_params": context.music_params.to_dict(),
                    "latest_results": {
                        stage.value: (
                            context.get_latest_result(stage).data
                            if context.get_latest_result(stage)
                            else None
                        )
                        for stage in WorkflowStage
                        if context.get_latest_result(stage)
                    },
                },
            )
            logger.info("已调度 Agent '%s' 执行阶段 '%s'", agent_name, context.current_stage.value)
        except Exception as exc:
            logger.error("调度 Agent '%s' 失败: %s", agent_name, exc)
            raise

    @staticmethod
    def _extract_music_params(
        step_data: dict[str, Any],
        existing_params: MusicParams,
    ) -> MusicParams:
        """
        从需求理解阶段的产出数据中提取并更新音乐参数。

        仅更新 step_data 中实际包含的字段，其余保留原值。

        Args:
            step_data:       阶段产出数据
            existing_params: 现有的音乐参数

        Returns:
            更新后的 MusicParams（新实例）
        """
        # 收集所有可更新的参数字段
        updates: dict[str, Any] = {}
        param_fields = ["genre", "sub_genre", "bpm", "key", "time_signature",
                        "structure", "emotion", "performance_style"]

        for field_name in param_fields:
            if field_name in step_data:
                updates[field_name] = step_data[field_name]

        # 也检查嵌套在 music_params 键下的参数
        if "music_params" in step_data and isinstance(step_data["music_params"], dict):
            for field_name in param_fields:
                if field_name in step_data["music_params"]:
                    updates[field_name] = step_data["music_params"][field_name]

        if updates:
            return existing_params.with_update(**updates)
        return existing_params

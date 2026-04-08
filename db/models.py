# -*- coding: utf-8 -*-
"""
数据模型定义模块

使用 Python dataclass 定义所有 SQLite 数据表对应的数据类。
每个数据类对应数据库中的一张表，字段与表列一一对应。
所有时间字段使用 ISO 8601 格式字符串存储。
JSON 类型的字段在数据库中以 TEXT 形式存储，读写时进行序列化/反序列化。
"""

from dataclasses import dataclass, field
from typing import Optional


# ============================================================================
# 用户信息表
# ============================================================================


@dataclass
class User:
    """
    用户信息数据模型

    存储应用的用户基本信息。MagicMusic 目前为单用户桌面应用，
    但预留多用户支持能力。

    对应数据库表: users
    """

    id: Optional[int] = None  # 主键，自增
    username: str = ""  # 用户名
    display_name: str = ""  # 显示名称（昵称）
    avatar_path: str = ""  # 头像文件路径
    preferences: str = "{}"  # 用户偏好设置（JSON 格式字符串）
    created_at: str = ""  # 创建时间（ISO 8601）
    updated_at: str = ""  # 最后更新时间（ISO 8601）


# ============================================================================
# 项目/歌曲信息表
# ============================================================================


@dataclass
class Project:
    """
    项目/歌曲信息数据模型

    每个项目代表一首歌曲的完整创作过程，包含主题、风格、参考作品等信息。
    项目贯穿作词、作谱、编曲三大流程。

    对应数据库表: projects
    """

    id: Optional[int] = None  # 主键，自增
    user_id: int = 0  # 所属用户 ID（外键 -> users.id）
    title: str = ""  # 项目/歌曲标题
    description: str = ""  # 项目描述（用户的灵感描述）
    theme: str = ""  # 主题（如：爱情、成长、旅行等）
    mood: str = "[]"  # 情感氛围列表（JSON 数组）
    genre: str = ""  # 音乐风格主类（如：流行、民谣）
    sub_genre: str = ""  # 音乐风格子类（如：华语流行、城市民谣）
    references: str = "[]"  # 参考歌曲列表（JSON 数组，元素为 {artist, song}）
    music_params: str = "{}"  # 音乐参数（JSON，含 bpm/key/time_signature/structure 等）
    status: str = "draft"  # 项目状态：draft/in_progress/completed/archived
    current_phase: str = ""  # 当前阶段：lyrics/score/arrangement/review
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# 歌词版本管理表
# ============================================================================


@dataclass
class Lyric:
    """
    歌词版本数据模型

    支持歌词的多版本管理，记录每次生成或修改的歌词内容。
    通过 version 字段区分不同版本，is_confirmed 标记最终确认版本。

    对应数据库表: lyrics
    """

    id: Optional[int] = None  # 主键，自增
    project_id: int = 0  # 所属项目 ID（外键 -> projects.id）
    version: int = 1  # 版本号（从 1 开始递增）
    content: str = ""  # 歌词正文内容
    structure: str = ""  # 歌词结构标注（如 Verse1/Chorus/Bridge 等）
    hook_line: str = ""  # 核心记忆点句（hook 句）
    keywords: str = "[]"  # 关键词列表（JSON 数组）
    ai_provider: str = ""  # 生成该版本所用的 AI 服务商
    ai_model: str = ""  # 生成该版本所用的 AI 模型
    prompt_used: str = ""  # 生成时使用的提示词
    is_confirmed: bool = False  # 是否为用户确认的最终版本
    feedback: str = ""  # 用户对该版本的反馈/修改意见
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# 简谱版本管理表
# ============================================================================


@dataclass
class Score:
    """
    简谱版本数据模型

    管理简谱（数字简谱：1234567）的多个版本。
    包含调性、BPM、拍号等音乐核心参数。

    对应数据库表: scores
    """

    id: Optional[int] = None  # 主键，自增
    project_id: int = 0  # 所属项目 ID（外键 -> projects.id）
    lyric_id: int = 0  # 关联歌词版本 ID（外键 -> lyrics.id）
    version: int = 1  # 版本号
    content: str = ""  # 简谱正文（数字简谱格式）
    key_signature: str = ""  # 调性（如 C大调、A小调）
    time_signature: str = "4/4"  # 拍号（如 4/4、3/4、6/8）
    bpm: int = 120  # 速度（每分钟拍数）
    structure: str = ""  # 曲式结构（如 Intro-Verse-Chorus-...）
    chord_progression: str = "[]"  # 和弦进行（JSON 数组）
    melody_contour: str = ""  # 旋律走向描述
    ai_provider: str = ""  # 生成该版本所用的 AI 服务商
    ai_model: str = ""  # 生成该版本所用的 AI 模型
    prompt_used: str = ""  # 生成时使用的提示词
    is_confirmed: bool = False  # 是否为用户确认的最终版本
    feedback: str = ""  # 用户反馈
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# 编曲方案管理表
# ============================================================================


@dataclass
class Arrangement:
    """
    编曲方案数据模型

    管理编曲的多个版本方案，包含乐器配置、动态层次、音色设计等信息。
    最终生成的音乐文件路径也记录在此。

    对应数据库表: arrangements
    """

    id: Optional[int] = None  # 主键，自增
    project_id: int = 0  # 所属项目 ID（外键 -> projects.id）
    lyric_id: int = 0  # 关联歌词版本 ID（外键 -> lyrics.id）
    score_id: int = 0  # 关联简谱版本 ID（外键 -> scores.id）
    version: int = 1  # 版本号
    description: str = ""  # 编曲方案描述
    instruments: str = "[]"  # 乐器配置列表（JSON 数组）
    dynamics: str = ""  # 动态层次设计描述
    sound_design: str = ""  # 音色设计描述
    reference_notes: str = ""  # 参考编曲分析笔记
    output_file_path: str = ""  # 生成的音频文件路径
    ai_provider: str = ""  # 使用的 AI 音乐生成服务商
    ai_model: str = ""  # 使用的 AI 模型
    prompt_used: str = ""  # 生成时使用的提示词
    is_confirmed: bool = False  # 是否为用户确认的最终版本
    feedback: str = ""  # 用户反馈
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# Agent 配置表
# ============================================================================


@dataclass
class Agent:
    """
    Agent 配置数据模型

    存储 Agent 的完整配置信息，包括角色定义、性格特征、专业能力等。
    支持用户在后台管理界面中修改、添加、删除和启用/关闭 Agent。

    对应数据库表: agents
    """

    id: Optional[int] = None  # 主键，自增
    name: str = ""  # Agent 名称（如 Magic、Word、Kiki、Cat）
    role: str = ""  # 角色定位（如 音乐总监、作词人）
    mission: str = ""  # 核心使命
    background: str = ""  # 背景设定
    personality: str = ""  # 性格特征
    expertise: str = "[]"  # 专业能力列表（JSON 数组）
    style: str = ""  # 表达风格
    strengths: str = "[]"  # 擅长项列表（JSON 数组）
    limits: str = "[]"  # 工作边界列表（JSON 数组）
    input_format: str = ""  # 接收输入类型
    output_format: str = ""  # 默认输出格式
    collaboration_rules: str = "{}"  # 协作规则（JSON 对象）
    decision_priority: int = 0  # 决策优先级（数字越大优先级越高）
    quality_standards: str = "[]"  # 质量标准列表（JSON 数组）
    typical_phrases: str = "[]"  # 典型话术列表（JSON 数组）
    is_default: bool = True  # 是否为系统默认 Agent（默认不可删除）
    enabled: bool = True  # 是否启用
    config_yaml: str = ""  # 原始 YAML 配置内容（用于导入导出）
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# Skill 配置表
# ============================================================================


@dataclass
class Skill:
    """
    Skill 技能配置数据模型

    存储 Skill 的定义和配置，包括功能描述、输入输出格式、依赖等。
    支持用户在后台管理界面中修改、添加、删除和启用/关闭 Skill。

    对应数据库表: skills
    """

    id: Optional[int] = None  # 主键，自增
    name: str = ""  # 技能名称（如 search_web、read_url）
    description: str = ""  # 功能描述
    module_path: str = ""  # 对应的 Python 模块路径（如 skills.search_web）
    input_schema: str = "{}"  # 输入参数定义（JSON Schema 格式）
    output_schema: str = "{}"  # 输出格式定义（JSON Schema 格式）
    dependencies: str = "[]"  # 依赖包列表（JSON 数组）
    is_default: bool = True  # 是否为系统默认 Skill
    enabled: bool = True  # 是否启用
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# MCP 配置表
# ============================================================================


@dataclass
class MCPConfig:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    transport_type: str = "stdio"
    command: str = ""
    args: str = "[]"
    url: str = ""
    headers: str = "{}"
    env_vars: str = "{}"
    is_default: bool = False
    enabled: bool = True
    created_at: str = ""
    updated_at: str = ""


# ============================================================================
# Agent-Skill 分配关系表（多对多关联）
# ============================================================================


@dataclass
class AgentSkillMap:
    """
    Agent-Skill 分配关系数据模型

    记录 Agent 和 Skill 之间的多对多分配关系。
    一个 Agent 可以拥有多个 Skill，一个 Skill 也可以分配给多个 Agent。

    对应数据库表: agent_skill_map
    """

    id: Optional[int] = None  # 主键，自增
    agent_id: int = 0  # Agent ID（外键 -> agents.id）
    skill_id: int = 0  # Skill ID（外键 -> skills.id）
    priority: int = 0  # 该 Skill 在该 Agent 中的优先级
    created_at: str = ""  # 创建时间


# ============================================================================
# 全局记忆表
# ============================================================================


@dataclass
class MemoryGlobal:
    """
    用户全局记忆数据模型

    第1层记忆：存储用户的长期偏好和习惯。
    生命周期为长期持久化，所有 Agent 可读，仅 Magic 或系统可写主字段。

    对应数据库表: memory_global
    """

    id: Optional[int] = None  # 主键，自增
    user_id: int = 0  # 所属用户 ID（外键 -> users.id）
    category: str = ""  # 记忆分类：fact/assumption/draft（事实/假设/草稿）
    key: str = ""  # 记忆键名（如 preferred_genres、lyric_preferences）
    value: str = ""  # 记忆值（JSON 格式字符串）
    confidence: float = 1.0  # 可信度（0.0-1.0，事实为1.0，假设较低）
    source: str = ""  # 来源（如 user_confirmed、agent_suggested）
    written_by: str = ""  # 写入者（Magic / system）
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# 项目级记忆表
# ============================================================================


@dataclass
class MemoryProject:
    """
    项目级共享记忆数据模型

    第2层记忆：存储项目级别的共享信息。
    生命周期为项目存续期间，完成后归档。
    所有 Agent 可读，各 Agent 可写自己负责的模块。

    对应数据库表: memory_project
    """

    id: Optional[int] = None  # 主键，自增
    project_id: int = 0  # 所属项目 ID（外键 -> projects.id）
    category: str = ""  # 记忆分类：fact/assumption/draft
    key: str = ""  # 记忆键名
    value: str = ""  # 记忆值（JSON 格式字符串）
    module: str = ""  # 所属模块（lyrics/melody/arrangement/general）
    confidence: float = 1.0  # 可信度
    written_by: str = ""  # 写入的 Agent 名称
    reviewed_by: str = ""  # 审核者（Magic 或 orchestrator）
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# Agent 私有记忆表
# ============================================================================


@dataclass
class MemoryAgent:
    """
    Agent 私有工作记忆数据模型

    第3层记忆：存储各 Agent 专属的工作笔记和中间推理。
    仅 Agent 本身可读写，跟随项目或跨项目累积。

    对应数据库表: memory_agent
    """

    id: Optional[int] = None  # 主键，自增
    agent_name: str = ""  # Agent 名称（如 Magic、Word、Kiki、Cat）
    project_id: Optional[int] = None  # 关联项目 ID（可为空表示跨项目记忆）
    category: str = ""  # 记忆分类：fact/assumption/draft
    key: str = ""  # 记忆键名
    value: str = ""  # 记忆值（JSON 格式字符串）
    notes: str = ""  # 备注说明
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# 决策日志表
# ============================================================================


@dataclass
class DecisionLog:
    """
    决策日志数据模型

    记录所有重要决策的日志，永久保留。
    所有 Agent 可读可追加，用于回溯决策过程。

    对应数据库表: decision_log
    """

    id: Optional[int] = None  # 主键，自增
    project_id: Optional[int] = None  # 关联项目 ID（外键 -> projects.id）
    agent_name: str = ""  # 做出决策的 Agent 名称
    decision: str = ""  # 决策内容
    reason: str = ""  # 决策理由
    status: str = "pending"  # 决策状态：confirmed/pending/rejected
    impact: str = ""  # 影响范围描述
    related_decisions: str = "[]"  # 关联的其他决策 ID 列表（JSON 数组）
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# AI 服务商配置表
# ============================================================================


@dataclass
class ApiProvider:
    """
    AI 服务商配置数据模型

    存储用户配置的多个 AI 服务商 API 信息。
    支持三类 API 用途：歌词文字生成(llm_lyrics)、简谱文字生成(llm_score)、
    音乐文件生成(music_gen)。支持多服务商切换和 fallback 机制。

    对应数据库表: api_providers
    """

    id: Optional[int] = None  # 主键，自增
    provider_name: str = ""  # 服务商名称（如 OpenAI、Anthropic、DeepSeek、Suno）
    api_type: str = ""  # API 用途类型：llm_lyrics / llm_score / music_gen
    api_key: str = ""  # API 密钥（加密存储）
    api_url: str = ""  # API 端点 URL
    model_name: str = ""  # 模型名称（如 gpt-4、claude-3、deepseek-chat）
    extra_params: str = "{}"  # 额外参数（JSON，如 temperature、max_tokens 等）
    enabled: bool = True  # 是否启用
    priority: int = 0  # 优先级（数字越大优先级越高，用于 fallback 排序）
    created_at: str = ""  # 创建时间
    updated_at: str = ""  # 最后更新时间


# ============================================================================
# 对话历史表
# ============================================================================


@dataclass
class ChatHistory:
    """
    对话历史数据模型

    记录用户与 Agent 之间的所有对话消息。
    支持多轮对话追踪和上下文回溯。

    对应数据库表: chat_history
    """

    id: Optional[int] = None  # 主键，自增
    project_id: Optional[int] = None  # 关联项目 ID（可为空表示非项目对话）
    user_id: int = 0  # 用户 ID（外键 -> users.id）
    session_id: str = ""  # 会话 ID（用于区分不同对话轮次）
    role: str = ""  # 消息角色：user / assistant / system
    agent_name: str = ""  # 响应的 Agent 名称（assistant 角色时填写）
    content: str = ""  # 消息内容
    message_type: str = "text"  # 消息类型：text / command / result / error
    metadata: str = "{}"  # 附加元数据（JSON，如 token 用量、延迟等）
    created_at: str = ""  # 创建时间


# ============================================================================
# 所有模型类的注册表，便于统一管理
# ============================================================================

ALL_MODELS = {
    "users": User,
    "projects": Project,
    "lyrics": Lyric,
    "scores": Score,
    "arrangements": Arrangement,
    "agents": Agent,
    "skills": Skill,
    "agent_skill_map": AgentSkillMap,
    "memory_global": MemoryGlobal,
    "memory_project": MemoryProject,
    "memory_agent": MemoryAgent,
    "decision_log": DecisionLog,
    "api_providers": ApiProvider,
    "chat_history": ChatHistory,
}
"""
所有模型类的注册表

键为数据库表名，值为对应的 dataclass 类。
用于 DatabaseManager 中的通用 CRUD 操作和表创建。
"""

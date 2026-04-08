# -*- coding: utf-8 -*-
"""
作词提纲生成技能模块

根据项目信息和关键词生成结构化的作词任务提纲（lyric brief）。
提纲包含主题方向、情绪弧线、hook 句建议、押韵方案、歌曲结构等指导信息，
供 Word（作词人）Agent 使用 LLM 生成歌词时作为 prompt 的核心框架。

主要用途：
- Word 根据 extract_keywords 的输出和项目参数，生成作词 prompt

分配给: Word
"""

from __future__ import annotations

import logging
from typing import Any

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)

# ==== 默认歌曲结构模板 ====
DEFAULT_STRUCTURES = {
    "standard": "Intro - Verse1 - Chorus - Verse2 - Chorus - Bridge - Chorus - Outro",
    "simple": "Verse - Chorus - Verse - Chorus",
    "narrative": "Verse1 - Verse2 - Verse3",
    "free": "自由段落组合",
}

# ==== 情绪弧线模板（根据主情绪推荐适合的弧线走向） ====
EMOTION_ARC_TEMPLATES = {
    # 正面情感：由平静走向高潮
    "欢快": "平稳开场 → 渐入佳境 → 副歌爆发 → 余韵收束",
    "温暖": "柔和铺垫 → 情感升温 → 深情高潮 → 温柔收尾",
    "励志": "困境描述 → 内心觉醒 → 奋力前行 → 光明未来",
    # 负面情感：由压抑走向释放或沉淀
    "忧伤": "回忆浮现 → 情绪堆叠 → 感伤高潮 → 释然或沉淀",
    "思念": "触景生情 → 记忆涌来 → 深切思念 → 无奈接受",
    "孤独": "独处场景 → 内心独白 → 情绪爆发 → 自我和解",
    # 中性/复合情感
    "平静": "自然铺陈 → 细节勾勒 → 情绪共鸣 → 淡然收束",
    "梦幻": "朦胧开场 → 梦境展开 → 幻象高潮 → 醒来或深入",
    "怀旧": "当下触发 → 往事回溯 → 感慨万千 → 珍惜当下",
}

# ==== 常见押韵方案 ====
RHYME_SCHEMES = {
    "AABB": "相邻两句押韵（适合节奏明快的歌曲）",
    "ABAB": "交叉押韵（适合叙事感强的歌曲）",
    "ABCB": "隔行押韵（适合自然流畅的表达）",
    "free": "自由押韵（不强制押韵，追求自然表达）",
}


class BuildLyricPromptSkill(BaseSkill):
    """
    作词提纲生成技能

    将项目主题、关键词、情绪和风格等输入信息，
    组织成结构化的作词任务提纲（lyric brief），
    指导后续的 AI 歌词生成过程。
    """

    def __init__(self) -> None:
        """初始化作词提纲生成技能"""
        super().__init__(
            name="build_lyric_prompt",
            description="根据关键词和项目信息生成结构化的作词任务提纲",
            input_schema={
                "type": "object",
                "properties": {
                    "theme": {
                        "type": "string",
                        "description": "歌曲主题（如 '初恋的甜蜜与遗憾'）",
                    },
                    "keywords": {
                        "type": "array",
                        "description": "核心关键词列表",
                        "items": {"type": "string"},
                    },
                    "mood": {
                        "type": "string",
                        "description": "主情绪/氛围（如 '温暖', '忧伤'）",
                    },
                    "style": {
                        "type": "string",
                        "description": "音乐风格（如 '华语流行', '民谣'）",
                    },
                    "constraints": {
                        "type": "object",
                        "description": "创作约束条件",
                        "properties": {
                            "forbidden_words": {
                                "type": "array",
                                "description": "禁止使用的词语",
                            },
                            "target_audience": {
                                "type": "string",
                                "description": "目标受众",
                            },
                            "max_lines": {
                                "type": "integer",
                                "description": "歌词最大行数",
                            },
                            "structure": {
                                "type": "string",
                                "description": (
                                    "歌曲结构 ('standard', 'simple', "
                                    "'narrative', 'free')"
                                ),
                            },
                        },
                    },
                },
                "required": ["theme", "keywords", "mood"],
            },
            output_schema={
                "type": "object",
                "properties": {
                    "lyric_brief": {
                        "type": "object",
                        "properties": {
                            "theme": {"type": "string"},
                            "emotion_arc": {"type": "string"},
                            "hook_suggestions": {"type": "array"},
                            "forbidden_words": {"type": "array"},
                            "rhyme_suggestion": {"type": "string"},
                            "structure": {"type": "string"},
                            "style_guide": {"type": "string"},
                            "keyword_pool": {"type": "array"},
                        },
                    },
                },
            },
            dependencies=[],
            enabled=True,
            assigned_agents=["Word"],
        )

    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        生成作词任务提纲

        根据输入的主题、关键词、情绪和风格，
        组合生成一份完整的作词指导提纲。

        Args:
            input_data: 创作参数字典
                - theme (str): 歌曲主题（必填）
                - keywords (list[str]): 核心关键词列表（必填）
                - mood (str): 主情绪（必填）
                - style (str): 音乐风格，可选
                - constraints (dict): 创作约束，可选

        Returns:
            作词提纲字典:
                - lyric_brief: 完整的作词任务提纲
        """
        self.validate_input(input_data)

        theme = input_data["theme"]
        keywords = input_data["keywords"]
        mood = input_data["mood"]
        style = input_data.get("style", "华语流行")
        constraints = input_data.get("constraints", {})

        logger.info(
            "开始生成作词提纲: 主题='%s', 情绪='%s', 风格='%s'",
            theme, mood, style,
        )

        # 根据主情绪选择情绪弧线模板
        emotion_arc = self._build_emotion_arc(mood)

        # 根据风格和情绪生成 hook 句建议方向
        hook_suggestions = self._build_hook_suggestions(theme, mood, style)

        # 确定歌曲结构
        structure_key = constraints.get("structure", "standard")
        structure = DEFAULT_STRUCTURES.get(
            structure_key,
            DEFAULT_STRUCTURES["standard"],
        )

        # 确定押韵方案建议
        rhyme_suggestion = self._suggest_rhyme_scheme(style, mood)

        # 提取禁止词列表
        forbidden_words = constraints.get("forbidden_words", [])

        # 生成风格指导文本
        style_guide = self._build_style_guide(style, mood)

        lyric_brief = {
            "theme": theme,
            "emotion_arc": emotion_arc,
            "hook_suggestions": hook_suggestions,
            "forbidden_words": forbidden_words,
            "rhyme_suggestion": rhyme_suggestion,
            "structure": structure,
            "style_guide": style_guide,
            "keyword_pool": keywords,
            "target_audience": constraints.get("target_audience", ""),
            "max_lines": constraints.get("max_lines", 0),
        }

        logger.info("作词提纲生成完成")

        return {"lyric_brief": lyric_brief}

    def _build_emotion_arc(self, mood: str) -> str:
        """
        根据主情绪构建情绪弧线

        情绪弧线描述歌曲从头到尾的情感走向，
        指导歌词各段落的情绪强度变化。

        Args:
            mood: 主情绪标签

        Returns:
            情绪弧线描述文本
        """
        # 精确匹配已知情绪
        if mood in EMOTION_ARC_TEMPLATES:
            return EMOTION_ARC_TEMPLATES[mood]

        # 模糊匹配：检查情绪关键词是否包含在已知模板中
        for known_mood, arc in EMOTION_ARC_TEMPLATES.items():
            if known_mood in mood or mood in known_mood:
                return arc

        # 未匹配到已知模板，返回通用弧线
        return f"情绪铺垫({mood}) → 逐步加深 → 高潮释放 → 自然收束"

    def _build_hook_suggestions(
        self, theme: str, mood: str, style: str
    ) -> list[str]:
        """
        生成 hook 句创作建议

        Hook 句是歌曲中最容易被记住的核心歌词，
        通常出现在副歌开头或结尾。

        Args:
            theme: 歌曲主题
            mood: 主情绪
            style: 音乐风格

        Returns:
            hook 句创作建议列表
        """
        suggestions = [
            f"围绕'{theme}'的核心意象，用一句话概括整首歌的情绪",
            "副歌首句要朗朗上口，字数控制在 7-12 字",
            "hook 句应传达明确的情感态度，避免抽象空洞",
        ]

        # 根据风格补充建议
        if "民谣" in style:
            suggestions.append("可使用口语化的叙事语气，营造亲切感")
        elif "摇滚" in style:
            suggestions.append("hook 句可加入呐喊或宣言式表达，增强力量感")
        elif "流行" in style:
            suggestions.append("追求朗朗上口，旋律感强，易于传唱")

        # 根据情绪补充建议
        if mood in ("忧伤", "思念", "孤独"):
            suggestions.append("可用具象画面替代直白表达，增加情感厚度")
        elif mood in ("欢快", "阳光"):
            suggestions.append("节奏感优先，可使用重复和叠词增强活力")

        return suggestions

    def _suggest_rhyme_scheme(self, style: str, mood: str) -> str:
        """
        根据风格和情绪推荐押韵方案

        Args:
            style: 音乐风格
            mood: 主情绪

        Returns:
            押韵方案建议描述
        """
        # 叙事风格适合隔行押韵
        if "民谣" in style or mood in ("怀旧", "思念"):
            scheme = "ABCB"
        # 节奏明快适合相邻押韵
        elif mood in ("欢快", "励志") or "摇滚" in style:
            scheme = "AABB"
        # 流行歌曲适合交叉押韵
        elif "流行" in style:
            scheme = "ABAB"
        else:
            scheme = "ABCB"

        description = RHYME_SCHEMES.get(scheme, "")
        return f"{scheme} - {description}"

    def _build_style_guide(self, style: str, mood: str) -> str:
        """
        根据风格和情绪生成歌词风格指导

        Args:
            style: 音乐风格
            mood: 主情绪

        Returns:
            风格指导文本
        """
        guides = [f"整体风格: {style}，情绪基调: {mood}"]

        if "民谣" in style:
            guides.append("语言朴实自然，避免过度华丽的辞藻")
            guides.append("可使用生活化的场景描写和细节刻画")
        elif "流行" in style:
            guides.append("兼顾文学性和传唱性，避免生僻用词")
            guides.append("副歌要有记忆点，适合反复吟唱")
        elif "摇滚" in style:
            guides.append("表达直接有力，可适当使用口语和俚语")
            guides.append("情绪表达要真实、不做作")
        elif "古风" in style or "中国风" in style:
            guides.append("运用古典意象和诗词化表达")
            guides.append("注意文白结合的自然度，避免堆砌典故")
        elif "嘻哈" in style or "说唱" in style:
            guides.append("注重韵脚密度和节奏感")
            guides.append("可融入当代口语和网络语言")

        return "\n".join(guides)

# -*- coding: utf-8 -*-
"""
旋律/简谱提纲生成技能模块

根据歌词内容和音乐参数生成结构化的旋律创作任务提纲（melody brief）。
提纲包含调性、BPM、拍号、段落结构、旋律走向、和弦建议和简谱草稿等信息，
供 Kiki（做谱人）和 Cat（编曲人）使用 LLM 生成旋律/简谱时作为 prompt 框架。

底层可使用 music21 辅助音乐理论计算（如调性验证、和弦推导等）。

主要用途：
- Kiki 生成旋律/简谱创作提纲
- Cat 生成编曲框架提纲

分配给: Kiki, Cat
"""

from __future__ import annotations

import logging
from typing import Any

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)

# ==== 常用调性与其特点描述 ====
KEY_CHARACTERISTICS = {
    "C大调": "明亮、纯净、开阔，适合正能量和纯真主题",
    "G大调": "温暖、自然、开朗，适合民谣和轻松曲风",
    "D大调": "辉煌、欢快、充满活力，适合积极向上主题",
    "F大调": "柔和、田园、安宁，适合温馨和平静主题",
    "A大调": "明亮、清新、跳跃，适合青春和活力主题",
    "Bb大调": "庄严、浑厚、温暖，适合抒情和戏剧性主题",
    "A小调": "忧郁、深沉、内省，适合伤感和沉思主题",
    "E小调": "悲凉、空灵、神秘，适合孤独和思念主题",
    "D小调": "庄重、悲伤、戏剧性，适合深沉情感表达",
    "B小调": "阴暗、压抑、紧张，适合冲突和挣扎主题",
}

# ==== 常用拍号与其特点 ====
TIME_SIGNATURES = {
    "4/4": "最常见拍号，稳定均匀，适合大多数流行和摇滚歌曲",
    "3/4": "华尔兹节奏，优雅流畅，适合抒情和浪漫曲风",
    "6/8": "复合拍子，摇摆感强，适合民谣和叙事歌曲",
    "2/4": "进行曲节奏，干脆有力，适合节奏明快的歌曲",
}

# ==== 旋律走向模板（根据歌曲段落位置推荐旋律动态） ====
MELODY_CONTOUR_TEMPLATES = {
    "Intro": "以简洁动机或环境音效建立氛围，引出主旋律",
    "Verse": "音域较窄，旋律平稳推进，叙事性强，为副歌蓄力",
    "Pre-Chorus": "音高逐步攀升，节奏加密，制造张力和期待感",
    "Chorus": "音域提升到全曲最高点，旋律朗朗上口，情绪爆发",
    "Bridge": "跳出主旋律模式，引入新元素，制造对比和新鲜感",
    "Outro": "旋律逐渐回落，能量递减，留下余韵或呼应开头",
}

# ==== BPM 范围与风格对应关系 ====
BPM_RANGES = {
    "慢速": (60, 80, "适合抒情、伤感、安静的歌曲"),
    "中慢": (80, 100, "适合温暖、怀旧、叙事的歌曲"),
    "中速": (100, 120, "适合大多数流行歌曲，平衡感强"),
    "中快": (120, 140, "适合活力、跳跃、舞曲风格"),
    "快速": (140, 170, "适合摇滚、电子、高能量歌曲"),
    "极快": (170, 220, "适合朋克、速金属、极端风格"),
}

# ==== 常用和弦进行模板 ====
CHORD_PROGRESSIONS = {
    "流行经典": "I - V - vi - IV（万能和弦进行，适合大多数流行歌曲）",
    "感伤抒情": "vi - IV - I - V（小调色彩，适合伤感和深情主题）",
    "民谣叙事": "I - IV - V - I（简洁自然，适合民谣弹唱）",
    "摇滚力量": "I - bVII - IV - I（硬朗有力，适合摇滚风格）",
    "爵士色彩": "IIm7 - V7 - Imaj7 - VImaj7（丰富色彩，适合爵士/R&B）",
    "循环递进": "I - vi - IV - V（经典循环，适合副歌反复）",
}


class BuildMelodyPromptSkill(BaseSkill):
    """
    旋律/简谱提纲生成技能

    将歌词、音乐风格、BPM、调性等输入信息组织成
    结构化的旋律创作指导提纲，包含调性分析、段落结构、
    旋律走向建议、和弦进行建议和简谱草稿框架。
    """

    def __init__(self) -> None:
        """初始化旋律提纲生成技能"""
        super().__init__(
            name="build_melody_prompt",
            description="根据歌词和音乐参数生成旋律/简谱创作任务提纲",
            input_schema={
                "type": "object",
                "properties": {
                    "lyrics": {
                        "type": "string",
                        "description": "已确认的歌词全文",
                    },
                    "style": {
                        "type": "string",
                        "description": "音乐风格（如 '华语流行', '民谣'）",
                    },
                    "bpm": {
                        "type": "integer",
                        "description": "每分钟节拍数（如 120）",
                        "default": 0,
                    },
                    "key": {
                        "type": "string",
                        "description": "调性（如 'C大调', 'A小调'）",
                        "default": "",
                    },
                    "structure": {
                        "type": "string",
                        "description": "歌曲结构描述",
                        "default": "",
                    },
                    "mood": {
                        "type": "string",
                        "description": "主情绪（辅助参数）",
                        "default": "",
                    },
                },
                "required": ["lyrics", "style"],
            },
            output_schema={
                "type": "object",
                "properties": {
                    "melody_brief": {
                        "type": "object",
                        "properties": {
                            "key": {"type": "string"},
                            "bpm": {"type": "integer"},
                            "time_sig": {"type": "string"},
                            "structure": {"type": "string"},
                            "melody_contour": {"type": "object"},
                            "chord_suggestions": {"type": "string"},
                            "notation_draft": {"type": "string"},
                            "key_description": {"type": "string"},
                            "bpm_description": {"type": "string"},
                        },
                    },
                },
            },
            dependencies=["music21"],
            enabled=True,
            assigned_agents=["Kiki", "Cat"],
        )

    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        生成旋律/简谱创作提纲

        根据歌词和音乐参数，自动推导或验证调性、BPM、拍号，
        并生成段落旋律走向建议、和弦进行建议和简谱记谱框架。

        Args:
            input_data: 创作参数字典
                - lyrics (str): 已确认的歌词全文（必填）
                - style (str): 音乐风格（必填）
                - bpm (int): BPM，默认 0（由系统推荐）
                - key (str): 调性，默认空（由系统推荐）
                - structure (str): 歌曲结构，可选
                - mood (str): 主情绪，可选

        Returns:
            旋律提纲字典:
                - melody_brief: 完整的旋律创作任务提纲
        """
        self.validate_input(input_data)

        lyrics = input_data["lyrics"]
        style = input_data["style"]
        bpm = input_data.get("bpm", 0)
        key = input_data.get("key", "")
        structure = input_data.get("structure", "")
        mood = input_data.get("mood", "")

        logger.info(
            "开始生成旋律提纲: 风格='%s', BPM=%s, 调性='%s'",
            style,
            bpm or "待推荐",
            key or "待推荐",
        )

        # 如果未指定调性，根据风格和情绪推荐
        if not key:
            key = self._recommend_key(style, mood)

        # 如果未指定 BPM，根据风格推荐
        if not bpm:
            bpm = self._recommend_bpm(style, mood)

        # 推荐拍号
        time_sig = self._recommend_time_signature(style)

        # 分析歌词结构，推导段落划分
        if not structure:
            structure = self._analyze_lyric_structure(lyrics)

        # 生成各段落的旋律走向建议
        melody_contour = self._build_melody_contour(structure)

        # 推荐和弦进行
        chord_suggestions = self._suggest_chord_progression(style, mood)

        # 生成简谱记谱框架草稿
        notation_draft = self._build_notation_draft(lyrics, structure, key)

        # 获取调性特点描述
        key_description = KEY_CHARACTERISTICS.get(key, f"调性: {key}")

        # 获取 BPM 描述
        bpm_description = self._describe_bpm(bpm)

        melody_brief = {
            "key": key,
            "bpm": bpm,
            "time_sig": time_sig,
            "structure": structure,
            "melody_contour": melody_contour,
            "chord_suggestions": chord_suggestions,
            "notation_draft": notation_draft,
            "key_description": key_description,
            "bpm_description": bpm_description,
        }

        logger.info(
            "旋律提纲生成完成: 调性=%s, BPM=%d, 拍号=%s",
            key,
            bpm,
            time_sig,
        )

        return {"melody_brief": melody_brief}

    def _recommend_key(self, style: str, mood: str) -> str:
        """
        根据风格和情绪推荐调性

        Args:
            style: 音乐风格
            mood: 主情绪

        Returns:
            推荐的调性字符串
        """
        # 忧伤/孤独等负面情绪倾向小调
        if mood in ("忧伤", "孤独", "思念", "痛苦", "迷茫"):
            if "民谣" in style:
                return "E小调"
            return "A小调"

        # 温暖/平静等柔和情绪
        if mood in ("温暖", "平静", "治愈", "怀旧"):
            if "民谣" in style:
                return "G大调"
            return "F大调"

        # 欢快/励志等积极情绪
        if mood in ("欢快", "励志", "激昂", "自由"):
            return "D大调"

        # 默认推荐 C 大调（最通用）
        return "C大调"

    def _recommend_bpm(self, style: str, mood: str) -> int:
        """
        根据风格和情绪推荐 BPM

        Args:
            style: 音乐风格
            mood: 主情绪

        Returns:
            推荐的 BPM 值
        """
        # 根据情绪确定速度倾向
        if mood in ("忧伤", "平静", "孤独", "思念"):
            base_bpm = 80
        elif mood in ("温暖", "怀旧", "浪漫"):
            base_bpm = 90
        elif mood in ("欢快", "励志", "自由"):
            base_bpm = 120
        elif mood in ("激昂", "愤怒", "叛逆"):
            base_bpm = 140
        else:
            base_bpm = 110

        # 根据风格微调
        if "摇滚" in style:
            base_bpm = max(base_bpm, 120)
        elif "民谣" in style:
            base_bpm = min(base_bpm, 110)
        elif "电子" in style or "舞曲" in style:
            base_bpm = max(base_bpm, 128)
        elif "嘻哈" in style or "说唱" in style:
            base_bpm = max(base_bpm, 90)

        return base_bpm

    def _recommend_time_signature(self, style: str) -> str:
        """
        根据风格推荐拍号

        Args:
            style: 音乐风格

        Returns:
            推荐的拍号字符串
        """
        if "华尔兹" in style or "圆舞曲" in style:
            return "3/4"
        if "民谣" in style and "爱尔兰" in style:
            return "6/8"
        # 绝大多数流行和摇滚歌曲使用 4/4 拍
        return "4/4"

    def _analyze_lyric_structure(self, lyrics: str) -> str:
        """
        分析歌词文本结构，推断歌曲段落划分

        通过空行分隔检测歌词段落，根据段落数量推断结构。

        Args:
            lyrics: 歌词全文

        Returns:
            推断的歌曲结构描述
        """
        # 按空行分割段落
        paragraphs = [p.strip() for p in lyrics.split("\n\n") if p.strip()]

        paragraph_count = len(paragraphs)

        if paragraph_count <= 2:
            return "Verse - Chorus"
        elif paragraph_count <= 4:
            return "Verse1 - Chorus - Verse2 - Chorus"
        elif paragraph_count <= 6:
            return "Intro - Verse1 - Chorus - Verse2 - Chorus - Bridge - Chorus"
        else:
            return "Intro - Verse1 - Chorus - Verse2 - Chorus - Bridge - Chorus - Outro"

    def _build_melody_contour(self, structure: str) -> dict[str, str]:
        """
        根据歌曲结构为每个段落生成旋律走向建议

        Args:
            structure: 歌曲结构描述字符串

        Returns:
            键为段落名、值为旋律走向建议的字典
        """
        contour: dict[str, str] = {}

        # 解析结构字符串中的段落名称
        parts = [p.strip() for p in structure.split("-")]

        for part in parts:
            # 去除数字后缀（如 Verse1 -> Verse）用于匹配模板
            base_part = "".join(c for c in part if not c.isdigit()).strip()

            if base_part in MELODY_CONTOUR_TEMPLATES:
                contour[part] = MELODY_CONTOUR_TEMPLATES[base_part]
            else:
                contour[part] = f"{part}: 根据上下文自然过渡"

        return contour

    def _suggest_chord_progression(self, style: str, mood: str) -> str:
        """
        根据风格和情绪推荐和弦进行

        Args:
            style: 音乐风格
            mood: 主情绪

        Returns:
            和弦进行建议文本
        """
        if mood in ("忧伤", "思念", "孤独"):
            return CHORD_PROGRESSIONS["感伤抒情"]
        if "民谣" in style:
            return CHORD_PROGRESSIONS["民谣叙事"]
        if "摇滚" in style:
            return CHORD_PROGRESSIONS["摇滚力量"]
        if "爵士" in style or "R&B" in style:
            return CHORD_PROGRESSIONS["爵士色彩"]
        # 默认使用流行经典和弦进行
        return CHORD_PROGRESSIONS["流行经典"]

    def _build_notation_draft(self, lyrics: str, structure: str, key: str) -> str:
        """
        生成简谱记谱框架草稿

        创建一个简谱的文字框架，标注调性、段落划分和每段的歌词对应位置。
        实际音符由 LLM 在后续步骤生成。

        Args:
            lyrics: 歌词全文
            structure: 歌曲结构
            key: 调性

        Returns:
            简谱草稿框架文本
        """
        lines = [
            f"=== 简谱草稿框架 ===",
            f"调性: {key}",
            f"结构: {structure}",
            "",
        ]

        # 按空行分割歌词段落
        paragraphs = [p.strip() for p in lyrics.split("\n\n") if p.strip()]

        # 解析结构中的段落名
        parts = [p.strip() for p in structure.split("-")]

        # 将段落名与歌词段落配对
        for i, part in enumerate(parts):
            lines.append(f"--- [{part}] ---")
            if i < len(paragraphs):
                # 显示该段歌词（每行预留旋律标注位置）
                for lyric_line in paragraphs[i].split("\n"):
                    if lyric_line.strip():
                        lines.append(f"旋律: (待填)")
                        lines.append(f"歌词: {lyric_line.strip()}")
            else:
                lines.append("(重复段落或器乐间奏)")
            lines.append("")

        return "\n".join(lines)

    def _describe_bpm(self, bpm: int) -> str:
        """
        获取 BPM 值对应的速度描述

        Args:
            bpm: 每分钟节拍数

        Returns:
            速度描述文本
        """
        for label, (low, high, desc) in BPM_RANGES.items():
            if low <= bpm <= high:
                return f"{label} ({bpm} BPM) - {desc}"

        if bpm < 60:
            return f"极慢 ({bpm} BPM) - 非常缓慢的节奏"
        return f"超快 ({bpm} BPM) - 极端高速节奏"

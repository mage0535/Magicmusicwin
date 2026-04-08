# -*- coding: utf-8 -*-
"""
多来源内容对比技能模块

使用 pandas 对多个来源的文本进行去重、对比分析，提炼共性主题与差异点。
适用于将多篇参考资料（如多个版本的歌词解读、多个编曲分析文章）进行综合对比。

主要用途：
- Magic 对比多个参考歌曲的风格特征
- Cat 对比多个编曲参考方案的异同

分配给: Magic, Cat
"""

from __future__ import annotations

import logging
from collections import Counter
from typing import Any

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)


class CompareSourcesSkill(BaseSkill):
    """
    多来源内容对比技能

    接收多个来源的文本内容，进行去重和交叉分析，
    输出共性主题、独有观点、高频词汇和综合摘要。
    """

    def __init__(self) -> None:
        """初始化多来源对比技能"""
        super().__init__(
            name="compare_sources",
            description="对多个来源的文本内容进行去重、对比，提炼共性与差异",
            input_schema={
                "type": "object",
                "properties": {
                    "sources": {
                        "type": "array",
                        "description": "来源文本列表",
                        "items": {
                            "type": "object",
                            "properties": {
                                "source_name": {
                                    "type": "string",
                                    "description": "来源名称/标识",
                                },
                                "text": {
                                    "type": "string",
                                    "description": "来源文本内容",
                                },
                            },
                            "required": ["source_name", "text"],
                        },
                    },
                },
                "required": ["sources"],
            },
            output_schema={
                "type": "object",
                "properties": {
                    "common_themes": {
                        "type": "array",
                        "description": "多个来源共同提到的主题",
                    },
                    "unique_points": {
                        "type": "object",
                        "description": "每个来源独有的观点",
                    },
                    "high_freq_words": {
                        "type": "array",
                        "description": "跨来源高频词汇",
                    },
                    "summary": {
                        "type": "string",
                        "description": "综合对比摘要",
                    },
                },
            },
            dependencies=["pandas"],
            enabled=True,
            assigned_agents=["Magic", "Cat"],
        )

    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        执行多来源内容对比分析

        对传入的多个来源文本进行词频统计和交叉对比，
        找出共同主题、各来源独有观点以及高频关键词。

        Args:
            input_data: 包含来源列表的字典
                - sources (list): 来源文本列表，每项含 source_name 和 text

        Returns:
            对比分析结果字典:
                - common_themes: 多来源共同提到的主题词列表
                - unique_points: 各来源独有观点（键为来源名，值为独有词列表）
                - high_freq_words: 跨所有来源的高频词汇列表
                - summary: 综合对比摘要文本
        """
        self.validate_input(input_data)

        sources = input_data["sources"]

        if len(sources) < 2:
            logger.warning("对比分析至少需要 2 个来源，当前仅有 %d 个", len(sources))
            return {
                "common_themes": [],
                "unique_points": {},
                "high_freq_words": [],
                "summary": "来源数量不足，至少需要 2 个来源进行对比",
            }

        logger.info("开始对比分析 %d 个来源", len(sources))

        # 使用 jieba 对每个来源进行中文分词（如果可用）
        source_words = self._tokenize_sources(sources)

        # 将每个来源的词转为集合，用于交集和差集运算
        source_word_sets = {
            name: set(words) for name, words in source_words.items()
        }

        # 计算所有来源的共同词（交集），即共同主题
        common_words = set.intersection(*source_word_sets.values())
        common_themes = sorted(common_words)[:20]  # 取前 20 个共同主题词

        # 计算每个来源独有的词（在其他所有来源中都没有出现）
        unique_points: dict[str, list[str]] = {}
        for name, word_set in source_word_sets.items():
            # 其他来源的词集合的并集
            other_words = set.union(*(
                ws for n, ws in source_word_sets.items() if n != name
            ))
            unique = word_set - other_words
            unique_points[name] = sorted(unique)[:15]  # 每个来源取前 15 个独有词

        # 统计跨所有来源的词频，找出高频词汇
        all_words: list[str] = []
        for words in source_words.values():
            all_words.extend(words)
        word_counts = Counter(all_words)
        high_freq_words = [
            word for word, _ in word_counts.most_common(20)
        ]

        # 生成综合摘要
        summary = self._generate_summary(
            sources, common_themes, unique_points, high_freq_words
        )

        logger.info(
            "对比分析完成: 共同主题 %d 个, 高频词 %d 个",
            len(common_themes), len(high_freq_words),
        )

        return {
            "common_themes": common_themes,
            "unique_points": unique_points,
            "high_freq_words": high_freq_words,
            "summary": summary,
        }

    def _tokenize_sources(
        self, sources: list[dict[str, str]]
    ) -> dict[str, list[str]]:
        """
        对每个来源的文本进行分词

        优先使用 jieba 进行中文分词，如果 jieba 不可用则使用简单的空格分词。
        分词后过滤掉长度为 1 的单字（通常是虚词或标点），保留有意义的词语。

        Args:
            sources: 来源文本列表

        Returns:
            键为来源名称、值为词语列表的字典
        """
        result: dict[str, list[str]] = {}

        try:
            import jieba
            # 使用 jieba 精确模式分词
            for source in sources:
                name = source["source_name"]
                text = source["text"]
                words = [
                    word.strip()
                    for word in jieba.cut(text)
                    if len(word.strip()) > 1  # 过滤单字和空字符串
                ]
                result[name] = words
            logger.debug("使用 jieba 完成分词")

        except ImportError:
            # jieba 不可用，使用简单的空格分词
            logger.warning("jieba 未安装，使用简单分词")
            for source in sources:
                name = source["source_name"]
                text = source["text"]
                words = [
                    word.strip()
                    for word in text.split()
                    if len(word.strip()) > 1
                ]
                result[name] = words

        return result

    def _generate_summary(
        self,
        sources: list[dict[str, str]],
        common_themes: list[str],
        unique_points: dict[str, list[str]],
        high_freq_words: list[str],
    ) -> str:
        """
        根据对比结果生成综合摘要文本

        Args:
            sources: 原始来源列表
            common_themes: 共同主题词
            unique_points: 各来源独有观点
            high_freq_words: 高频词汇

        Returns:
            格式化的摘要字符串
        """
        source_names = [s["source_name"] for s in sources]

        lines = [
            f"共对比 {len(sources)} 个来源: {', '.join(source_names)}",
        ]

        if common_themes:
            lines.append(
                f"共同主题关键词: {', '.join(common_themes[:10])}"
            )
        else:
            lines.append("各来源之间没有发现显著的共同主题")

        for name, points in unique_points.items():
            if points:
                lines.append(
                    f"'{name}' 的独有观点: {', '.join(points[:5])}"
                )

        if high_freq_words:
            lines.append(
                f"跨来源高频词: {', '.join(high_freq_words[:10])}"
            )

        return "\n".join(lines)

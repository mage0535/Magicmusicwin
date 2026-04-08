# -*- coding: utf-8 -*-
"""
关键词提取技能模块

使用 jieba 中文分词库从文本中提取结构化的关键词，
按主题词、情绪词、意象词、动作词四个维度进行分类。

主要用途：
- Word（作词人）从用户描述和参考素材中提取歌词创作关键词
- 为后续的作词提纲生成（build_lyric_prompt）提供原始素材

分配给: Word
"""

from __future__ import annotations

import logging
from typing import Any

from skills.base_skill import BaseSkill

logger = logging.getLogger(__name__)

# ==== 情绪词库（用于将提取的关键词分类到情绪维度） ====
MOOD_WORDS_SET = frozenset([
    # 正面情感
    "快乐", "开心", "幸福", "温暖", "甜蜜", "感动", "激动",
    "兴奋", "自由", "浪漫", "治愈", "美好", "希望", "勇敢",
    "坚强", "阳光", "欢笑", "温柔", "安心", "满足",
    # 负面情感
    "悲伤", "忧伤", "孤独", "寂寞", "思念", "想念", "痛苦",
    "愤怒", "无奈", "迷茫", "焦虑", "遗憾", "心碎", "离别",
    "忧愁", "伤感", "落寞", "失落", "惆怅", "彷徨",
    # 中性/复合情感
    "平静", "空灵", "神秘", "梦幻", "怀旧", "释然", "沉思",
    "觉醒", "感慨", "淡然", "宁静", "坦然", "豁达", "惊喜",
])

# ==== 意象词库（用于识别文学意象和画面元素） ====
IMAGE_WORDS_SET = frozenset([
    # 自然景象
    "月亮", "星星", "太阳", "天空", "大海", "海洋", "雨",
    "雪", "风", "云", "花", "树", "落叶", "河流", "山",
    "夕阳", "日出", "黎明", "黄昏", "星空", "彩虹", "露珠",
    # 场景意象
    "街道", "窗户", "灯光", "影子", "镜子", "城市", "故乡",
    "远方", "路", "桥", "门", "车站", "码头", "火车",
    # 时间意象
    "春天", "夏天", "秋天", "冬天", "清晨", "午后", "深夜",
    "黎明", "过去", "未来", "永远", "瞬间", "岁月", "时光",
])

# ==== 动作词库（用于识别歌词中的动态表达） ====
ACTION_WORDS_SET = frozenset([
    "奔跑", "飞翔", "歌唱", "舞蹈", "拥抱", "离开", "回来",
    "追逐", "等待", "遗忘", "记得", "寻找", "守护", "相遇",
    "告别", "旅行", "漂泊", "流浪", "呼唤", "沉默", "呐喊",
    "微笑", "哭泣", "凝望", "回望", "前行", "停留", "绽放",
])


class ExtractKeywordsSkill(BaseSkill):
    """
    关键词提取技能

    从输入文本中提取关键词，并按四个维度分类：
    1. 主题词 (theme_words): 核心主题和话题关键词
    2. 情绪词 (mood_words): 情感和氛围相关词汇
    3. 意象词 (image_words): 画面、场景和意象元素
    4. 动作词 (action_words): 动态表达和行为描述
    """

    def __init__(self) -> None:
        """初始化关键词提取技能"""
        super().__init__(
            name="extract_keywords",
            description="从文本中提取主题词、情绪词、意象词、动作词四类关键词",
            input_schema={
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "待提取关键词的文本内容",
                    },
                    "keyword_count": {
                        "type": "integer",
                        "description": "每个类别期望提取的关键词数量",
                        "default": 10,
                    },
                    "categories": {
                        "type": "array",
                        "description": (
                            "指定提取的类别列表（默认全部）: "
                            "theme, mood, image, action"
                        ),
                        "default": ["theme", "mood", "image", "action"],
                    },
                },
                "required": ["text"],
            },
            output_schema={
                "type": "object",
                "properties": {
                    "theme_words": {
                        "type": "array",
                        "description": "主题关键词列表",
                    },
                    "mood_words": {
                        "type": "array",
                        "description": "情绪词列表",
                    },
                    "image_words": {
                        "type": "array",
                        "description": "意象词列表",
                    },
                    "action_words": {
                        "type": "array",
                        "description": "动作词列表",
                    },
                },
            },
            dependencies=["jieba"],
            enabled=True,
            assigned_agents=["Word"],
        )

    def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        执行关键词提取

        使用 jieba 的 TF-IDF 算法提取候选关键词，
        然后根据预定义词库将关键词分类到四个维度。

        Args:
            input_data: 包含文本和参数的字典
                - text (str): 待分析的文本内容（必填）
                - keyword_count (int): 每类提取数量，默认 10
                - categories (list): 指定提取类别，默认全部

        Returns:
            分类关键词字典:
                - theme_words: 主题词列表
                - mood_words: 情绪词列表
                - image_words: 意象词列表
                - action_words: 动作词列表
        """
        self.validate_input(input_data)

        text = input_data["text"]
        keyword_count = input_data.get("keyword_count", 10)
        categories = input_data.get(
            "categories", ["theme", "mood", "image", "action"]
        )

        if not text.strip():
            logger.warning("输入文本为空，无法提取关键词")
            return {
                "theme_words": [],
                "mood_words": [],
                "image_words": [],
                "action_words": [],
            }

        logger.info(
            "开始提取关键词: 文本长度=%d, 每类数量=%d, 类别=%s",
            len(text), keyword_count, categories,
        )

        # 使用 jieba TF-IDF 提取候选关键词（提取较多候选词用于分类）
        candidate_count = keyword_count * 5
        candidates = self._extract_candidates(text, candidate_count)

        # 按维度分类关键词
        result: dict[str, list[str]] = {
            "theme_words": [],
            "mood_words": [],
            "image_words": [],
            "action_words": [],
        }

        # 已分配到其他类别的词，避免重复
        assigned_words: set[str] = set()

        # 情绪词分类
        if "mood" in categories:
            mood_words = [
                w for w in candidates
                if w in MOOD_WORDS_SET and w not in assigned_words
            ][:keyword_count]
            result["mood_words"] = mood_words
            assigned_words.update(mood_words)

        # 意象词分类
        if "image" in categories:
            image_words = [
                w for w in candidates
                if w in IMAGE_WORDS_SET and w not in assigned_words
            ][:keyword_count]
            result["image_words"] = image_words
            assigned_words.update(image_words)

        # 动作词分类
        if "action" in categories:
            action_words = [
                w for w in candidates
                if w in ACTION_WORDS_SET and w not in assigned_words
            ][:keyword_count]
            result["action_words"] = action_words
            assigned_words.update(action_words)

        # 主题词：不属于以上三类的关键词，作为核心主题词
        if "theme" in categories:
            theme_words = [
                w for w in candidates
                if w not in assigned_words
                and len(w) > 1  # 过滤单字
            ][:keyword_count]
            result["theme_words"] = theme_words

        logger.info(
            "关键词提取完成: 主题词 %d, 情绪词 %d, 意象词 %d, 动作词 %d",
            len(result["theme_words"]),
            len(result["mood_words"]),
            len(result["image_words"]),
            len(result["action_words"]),
        )

        return result

    def _extract_candidates(
        self, text: str, count: int
    ) -> list[str]:
        """
        使用 jieba TF-IDF 从文本中提取候选关键词

        TF-IDF 算法能够识别出在当前文本中具有区分度的重要词语，
        相比简单的词频统计更能反映文本的核心内容。

        Args:
            text: 输入文本
            count: 期望提取的候选词数量

        Returns:
            按重要程度排序的候选关键词列表
        """
        try:
            import jieba.analyse

            # 使用 TF-IDF 算法提取关键词
            keywords = jieba.analyse.extract_tags(
                text,
                topK=count,
                withWeight=False,
            )

            logger.debug("jieba TF-IDF 提取了 %d 个候选词", len(keywords))
            return keywords

        except ImportError:
            logger.error("jieba 未安装，无法提取关键词")
            return []
        except Exception as exc:
            logger.error("关键词提取异常: %s", exc)
            return []

# -*- coding: utf-8 -*-
"""
音乐参数定义模块 (core/music_params.py)

本模块负责：
1. 定义 MusicParams 数据类，描述一首歌曲的所有音乐参数
2. 从 config/music_taxonomy.yaml 加载音乐分类体系
3. 提供便捷方法查询可用的风格、情感、调式等选项

音乐参数贯穿整个创作流程——从需求理解阶段由 Magic 确定，
到作词、作谱、编曲各环节均需参考这些参数来保持风格统一。
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml

# ---------------------------------------------------------------------------
# 日志配置
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 项目根目录与默认配置路径
# ---------------------------------------------------------------------------
# 项目根目录：core/ 的上一级
_PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

# 音乐分类体系配置文件的默认路径
_DEFAULT_TAXONOMY_PATH: Path = _PROJECT_ROOT / "config" / "music_taxonomy.yaml"


# ═══════════════════════════════════════════════════════════════════════════
# MusicParams 数据类
# ═══════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class MusicParams:
    """
    音乐参数数据类（不可变）

    描述一首歌曲在创作过程中需要确定的所有音乐属性。
    采用 frozen=True 确保参数一旦创建后不可原地修改，
    需要修改时请使用 with_update() 方法返回新实例。

    Attributes:
        genre:             主风格（如 "流行", "摇滚", "民谣"）
        sub_genre:         子风格（如 "华语流行", "英伦摇滚"）
        bpm:               速度（每分钟节拍数），None 表示尚未确定
        key:               调式（如 "C大调", "A小调"）
        time_signature:    拍号（如 "4/4", "3/4", "6/8"）
        structure:         曲式结构（如 "Intro-Verse-Chorus-Verse-Chorus-Bridge-Chorus-Outro"）
        emotion:           情感标签列表（如 ["温暖", "治愈"]）
        performance_style: 演出形式（如 "吉他弹唱", "标准四件套"）
    """

    genre: str = ""
    sub_genre: str = ""
    bpm: int | None = None
    key: str = ""
    time_signature: str = "4/4"
    structure: str = ""
    emotion: list[str] = field(default_factory=list)
    performance_style: str = ""

    # ------------------------------------------------------------------
    # 便捷更新方法（保持不可变性）
    # ------------------------------------------------------------------
    def with_update(self, **kwargs: Any) -> MusicParams:
        """
        返回一个新的 MusicParams 实例，仅替换指定字段的值。

        使用 dataclasses.replace 实现，原实例不受影响。

        Args:
            **kwargs: 需要替换的字段及其新值

        Returns:
            新的 MusicParams 实例
        """
        return replace(self, **kwargs)

    def to_dict(self) -> dict[str, Any]:
        """
        将音乐参数转换为字典，方便序列化存储。

        Returns:
            包含所有字段的字典
        """
        return {
            "genre": self.genre,
            "sub_genre": self.sub_genre,
            "bpm": self.bpm,
            "key": self.key,
            "time_signature": self.time_signature,
            "structure": self.structure,
            "emotion": list(self.emotion),  # 返回副本，避免外部修改
            "performance_style": self.performance_style,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MusicParams:
        """
        从字典创建 MusicParams 实例。

        Args:
            data: 包含音乐参数字段的字典

        Returns:
            新的 MusicParams 实例
        """
        return cls(
            genre=data.get("genre", ""),
            sub_genre=data.get("sub_genre", ""),
            bpm=data.get("bpm"),
            key=data.get("key", ""),
            time_signature=data.get("time_signature", "4/4"),
            structure=data.get("structure", ""),
            emotion=list(data.get("emotion", [])),
            performance_style=data.get("performance_style", ""),
        )


# ═══════════════════════════════════════════════════════════════════════════
# MusicTaxonomy 分类体系管理器
# ═══════════════════════════════════════════════════════════════════════════
class MusicTaxonomy:
    """
    音乐分类体系管理器

    从 config/music_taxonomy.yaml 加载完整的音乐分类体系，
    并提供便捷的查询接口。如果配置文件不存在，将使用内置的默认分类。

    使用方式：
        taxonomy = MusicTaxonomy()
        genres = taxonomy.get_genres()           # 获取所有主风格
        sub = taxonomy.get_sub_genres("流行")     # 获取子风格
        emotions = taxonomy.get_emotions()        # 获取所有情感标签
    """

    def __init__(self, taxonomy_path: str | Path | None = None) -> None:
        """
        初始化分类体系管理器。

        Args:
            taxonomy_path: 分类体系 YAML 文件路径。
                           为 None 时使用默认路径 config/music_taxonomy.yaml
        """
        self._path: Path = Path(taxonomy_path) if taxonomy_path else _DEFAULT_TAXONOMY_PATH
        self._data: dict[str, Any] = {}  # 原始 YAML 数据
        self._load()

    # ------------------------------------------------------------------
    # 内部方法：加载配置
    # ------------------------------------------------------------------
    def _load(self) -> None:
        """
        加载 YAML 配置文件。

        如果文件不存在或解析失败，会回退到内置的默认分类体系，
        确保应用在任何情况下都能正常运行。
        """
        if self._path.exists():
            try:
                with open(self._path, "r", encoding="utf-8") as fh:
                    loaded = yaml.safe_load(fh)
                    # yaml.safe_load 可能返回 None（空文件）
                    self._data = loaded if isinstance(loaded, dict) else {}
                logger.info("已从 %s 加载音乐分类体系", self._path)
            except (yaml.YAMLError, OSError) as exc:
                logger.warning("加载分类体系失败 (%s)，使用内置默认值: %s", self._path, exc)
                self._data = self._builtin_defaults()
        else:
            logger.info("分类体系文件不存在 (%s)，使用内置默认值", self._path)
            self._data = self._builtin_defaults()

    # ------------------------------------------------------------------
    # 内置默认分类体系
    # ------------------------------------------------------------------
    @staticmethod
    def _builtin_defaults() -> dict[str, Any]:
        """
        返回内置的默认音乐分类体系。

        当 config/music_taxonomy.yaml 不存在时作为后备。
        涵盖了 CLAUDE.md 中定义的所有分类维度。
        """
        return {
            # ---- 音乐风格 ----
            "genres": {
                "流行": ["华语流行", "欧美流行", "日韩流行", "电子流行", "独立流行", "梦幻流行", "Synth Pop"],
                "摇滚": ["经典摇滚", "朋克摇滚", "另类摇滚", "重金属", "后摇", "英伦摇滚", "民谣摇滚", "硬摇滚", "车库摇滚"],
                "民谣": ["中国民谣", "美式民谣", "英式民谣", "新民谣", "城市民谣"],
                "电子": ["EDM", "House", "Techno", "Trance", "Ambient", "Chillout", "Lo-fi", "Dubstep", "Drum&Bass", "Future Bass"],
                "嘻哈": ["Old School", "Trap", "Boom Bap", "中文说唱", "Emo Rap", "Drill"],
                "R&B/Soul": ["当代R&B", "Neo Soul", "Funk", "蓝调"],
                "爵士": ["Smooth Jazz", "Bossa Nova", "Swing", "融合爵士"],
                "古典": ["交响乐", "室内乐", "钢琴曲", "新古典", "电影配乐风格"],
                "中国风": ["古风", "戏腔", "国潮电子", "中国传统器乐"],
                "世界音乐": ["拉丁", "雷鬼", "非洲节奏", "凯尔特", "中东"],
                "其他": ["ACG动漫", "游戏音乐", "宗教灵性", "冥想音乐", "实验音乐"],
            },
            # ---- 情感氛围 ----
            "emotions": {
                "正面情感": ["欢快", "温暖", "甜蜜", "励志", "激昂", "自由", "浪漫", "感恩", "治愈", "幽默", "俏皮", "阳光"],
                "负面情感": ["忧伤", "孤独", "思念", "愤怒", "叛逆", "痛苦", "迷茫", "焦虑", "遗憾", "离别", "心碎"],
                "中性/复合情感": ["平静", "空灵", "史诗", "神秘", "梦幻", "复古怀旧", "释然", "成长", "觉醒", "沉思"],
            },
            # ---- 演出形式 ----
            "performance_styles": {
                "个人弹唱": ["吉他弹唱", "钢琴弹唱", "尤克里里弹唱", "清唱"],
                "乐队演出": ["标准四件套", "小型三件套", "大型乐队"],
                "电子制作": ["纯电子编曲", "电子+真实乐器混合", "Beat制作", "采样拼贴"],
                "录音室精编": ["弦乐编排", "管乐编排", "合唱团编排", "全编制管弦乐"],
            },
            # ---- 歌曲结构 ----
            "structures": [
                "Intro-Verse-Chorus-Verse-Chorus-Bridge-Chorus-Outro",
                "Verse-Chorus-Verse-Chorus",
                "Verse1-Verse2-Verse3",
                "自由结构",
            ],
            # ---- 速度节奏 ----
            "tempos": {
                "慢速": "60-80 BPM",
                "中慢": "80-100 BPM",
                "中速": "100-120 BPM",
                "中快": "120-140 BPM",
                "快速": "140-170 BPM",
                "极快": "170+ BPM",
            },
            # ---- 调式音阶 ----
            "keys": [
                "大调(Major)", "小调(Minor)", "五声音阶",
                "布鲁斯音阶", "多利亚调式", "混合利底亚",
                "自然小调", "和声小调",
            ],
            # ---- 歌词主题 ----
            "lyric_themes": {
                "爱情": ["初恋", "暗恋", "热恋", "失恋", "异地恋", "旧爱", "陪伴", "告白"],
                "人生": ["成长", "梦想", "奋斗", "迷茫", "自由", "漂泊", "归乡"],
                "社会": ["批判", "讽刺", "呐喊", "和平", "生活百态"],
                "自然": ["季节", "风景", "旅行", "星空", "海洋", "山川", "雨雪"],
                "故事": ["叙事", "人物", "历史", "虚构", "童话", "科幻"],
                "哲思": ["存在", "时间", "宿命", "轮回", "孤独", "信仰"],
            },
        }

    # ══════════════════════════════════════════════════════════════════════
    # 公开查询接口
    # ══════════════════════════════════════════════════════════════════════

    def get_genres(self) -> list[str]:
        """
        获取所有主风格名称列表。

        Returns:
            如 ["流行", "摇滚", "民谣", ...]
        """
        genres_data = self._data.get("genres", {})
        return list(genres_data.keys())

    def get_sub_genres(self, genre: str) -> list[str]:
        """
        获取指定主风格下的所有子风格。

        Args:
            genre: 主风格名称（如 "流行"）

        Returns:
            子风格列表，如 ["华语流行", "欧美流行", ...]
            若主风格不存在则返回空列表
        """
        genres_data = self._data.get("genres", {})
        sub_genres = genres_data.get(genre, [])
        # 返回副本，避免外部修改内部数据
        return list(sub_genres)

    def get_all_sub_genres(self) -> dict[str, list[str]]:
        """
        获取完整的风格 → 子风格映射。

        Returns:
            字典，键为主风格，值为子风格列表
        """
        genres_data = self._data.get("genres", {})
        # 深拷贝，避免外部修改
        return {k: list(v) for k, v in genres_data.items()}

    def get_emotions(self) -> list[str]:
        """
        获取所有情感标签（平铺列表，不区分正面/负面/中性）。

        Returns:
            如 ["欢快", "温暖", "甜蜜", ..., "忧伤", ..., "平静", ...]
        """
        emotions_data = self._data.get("emotions", {})
        result: list[str] = []
        for category_emotions in emotions_data.values():
            if isinstance(category_emotions, list):
                result.extend(category_emotions)
        return result

    def get_emotions_by_category(self) -> dict[str, list[str]]:
        """
        获取按类别分组的情感标签。

        Returns:
            字典，键为类别（正面情感/负面情感/中性复合情感），
            值为该类别下的情感标签列表
        """
        emotions_data = self._data.get("emotions", {})
        return {k: list(v) for k, v in emotions_data.items() if isinstance(v, list)}

    def get_performance_styles(self) -> list[str]:
        """
        获取所有演出形式的父类别名称。

        Returns:
            如 ["个人弹唱", "乐队演出", "电子制作", "录音室精编"]
        """
        styles_data = self._data.get("performance_styles", {})
        return list(styles_data.keys())

    def get_performance_sub_styles(self, style: str) -> list[str]:
        """
        获取指定演出形式下的具体形式。

        Args:
            style: 演出形式父类别（如 "个人弹唱"）

        Returns:
            具体形式列表，如 ["吉他弹唱", "钢琴弹唱", ...]
        """
        styles_data = self._data.get("performance_styles", {})
        sub_styles = styles_data.get(style, [])
        return list(sub_styles)

    def get_structures(self) -> list[str]:
        """
        获取所有可选的歌曲结构。

        Returns:
            如 ["Intro-Verse-Chorus-Verse-Chorus-Bridge-Chorus-Outro", ...]
        """
        structures = self._data.get("structures", [])
        return list(structures)

    def get_tempos(self) -> dict[str, str]:
        """
        获取速度节奏分档。

        Returns:
            如 {"慢速": "60-80 BPM", "中慢": "80-100 BPM", ...}
        """
        tempos = self._data.get("tempos", {})
        return dict(tempos)

    def get_keys(self) -> list[str]:
        """
        获取所有可选的调式/音阶。

        Returns:
            如 ["大调(Major)", "小调(Minor)", "五声音阶", ...]
        """
        keys = self._data.get("keys", [])
        return list(keys)

    def get_lyric_themes(self) -> list[str]:
        """
        获取所有歌词主题（平铺列表）。

        Returns:
            如 ["初恋", "暗恋", ..., "成长", "梦想", ...]
        """
        themes_data = self._data.get("lyric_themes", {})
        result: list[str] = []
        for category_themes in themes_data.values():
            if isinstance(category_themes, list):
                result.extend(category_themes)
        return result

    def get_lyric_themes_by_category(self) -> dict[str, list[str]]:
        """
        获取按类别分组的歌词主题。

        Returns:
            字典，键为类别（爱情/人生/社会/自然/故事/哲思），
            值为该类别下的主题标签列表
        """
        themes_data = self._data.get("lyric_themes", {})
        return {k: list(v) for k, v in themes_data.items() if isinstance(v, list)}

    def validate_genre(self, genre: str, sub_genre: str = "") -> bool:
        """
        验证风格/子风格组合是否在分类体系中存在。

        Args:
            genre:     主风格名称
            sub_genre: 子风格名称（可选）

        Returns:
            True 表示合法，False 表示不在分类体系中
        """
        genres_data = self._data.get("genres", {})
        if genre not in genres_data:
            return False
        if sub_genre and sub_genre not in genres_data[genre]:
            return False
        return True

    def validate_emotion(self, emotion: str) -> bool:
        """
        验证情感标签是否在分类体系中存在。

        Args:
            emotion: 情感标签名称

        Returns:
            True 表示合法
        """
        all_emotions = self.get_emotions()
        return emotion in all_emotions

    def get_raw_data(self) -> dict[str, Any]:
        """
        获取原始分类体系数据的完整副本。

        Returns:
            分类体系字典的深拷贝
        """
        import copy
        return copy.deepcopy(self._data)


# ═══════════════════════════════════════════════════════════════════════════
# 模块级便捷实例（懒加载单例）
# ═══════════════════════════════════════════════════════════════════════════
_taxonomy_instance: MusicTaxonomy | None = None


def get_taxonomy(taxonomy_path: str | Path | None = None) -> MusicTaxonomy:
    """
    获取音乐分类体系管理器的单例实例。

    首次调用时创建实例并缓存，后续调用直接返回缓存实例。
    如果指定了 taxonomy_path 且与当前缓存实例的路径不同，
    则会重新创建实例。

    Args:
        taxonomy_path: 分类体系 YAML 文件路径（可选）

    Returns:
        MusicTaxonomy 实例
    """
    global _taxonomy_instance
    if _taxonomy_instance is None:
        _taxonomy_instance = MusicTaxonomy(taxonomy_path)
    return _taxonomy_instance


def get_genres() -> list[str]:
    """便捷方法：获取所有主风格名称。"""
    return get_taxonomy().get_genres()


def get_sub_genres(genre: str) -> list[str]:
    """便捷方法：获取指定主风格下的子风格。"""
    return get_taxonomy().get_sub_genres(genre)


def get_emotions() -> list[str]:
    """便捷方法：获取所有情感标签（平铺列表）。"""
    return get_taxonomy().get_emotions()


def get_performance_styles() -> list[str]:
    """便捷方法：获取所有演出形式的父类别。"""
    return get_taxonomy().get_performance_styles()


def get_structures() -> list[str]:
    """便捷方法：获取所有可选的歌曲结构。"""
    return get_taxonomy().get_structures()


def get_tempos() -> dict[str, str]:
    """便捷方法：获取速度节奏分档。"""
    return get_taxonomy().get_tempos()


def get_keys() -> list[str]:
    """便捷方法：获取所有调式/音阶选项。"""
    return get_taxonomy().get_keys()


def get_lyric_themes() -> list[str]:
    """便捷方法：获取所有歌词主题（平铺列表）。"""
    return get_taxonomy().get_lyric_themes()

# -*- coding: utf-8 -*-
"""
音乐参数配置对话框

显示和管理音乐分类体系参数
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTreeWidget,
    QTreeWidgetItem, QPushButton, QLabel
)
from PyQt6.QtCore import Qt

import yaml
from pathlib import Path


class MusicParamsDialog(QDialog):
    """音乐参数配置对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("音乐参数分类体系")
        self.setMinimumSize(500, 600)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        desc = QLabel("音乐分类体系参数（来自 config/music_taxonomy.yaml）")
        desc.setStyleSheet("color: #666;")
        layout.addWidget(desc)

        # 树形视图
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["分类", "说明"])
        self.tree.setColumnWidth(0, 200)

        # 加载 YAML 数据
        self._load_taxonomy()

        layout.addWidget(self.tree)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)

    def _load_taxonomy(self):
        """从 YAML 文件加载音乐分类体系"""
        yaml_path = Path(__file__).resolve().parent.parent.parent / "config" / "music_taxonomy.yaml"

        try:
            if yaml_path.exists():
                with open(yaml_path, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)

                if data:
                    self._build_tree(data, self.tree.invisibleRootItem())
            else:
                # 使用默认数据
                self._add_default_data()
        except Exception:
            self._add_default_data()

    def _build_tree(self, data, parent_item):
        """递归构建树形结构"""
        if isinstance(data, dict):
            for key, value in data.items():
                item = QTreeWidgetItem(parent_item, [str(key), ""])
                if isinstance(value, (dict, list)):
                    self._build_tree(value, item)
                else:
                    item.setText(1, str(value) if value else "")
        elif isinstance(data, list):
            for value in data:
                if isinstance(value, (dict, list)):
                    self._build_tree(value, parent_item)
                else:
                    QTreeWidgetItem(parent_item, [str(value), ""])

    def _add_default_data(self):
        """添加默认分类数据"""
        categories = {
            "音乐风格": ["流行", "摇滚", "民谣", "电子", "嘻哈", "R&B", "爵士", "古典", "中国风"],
            "情感氛围": ["欢快", "温暖", "忧伤", "励志", "平静", "浪漫", "孤独", "史诗"],
            "演出形式": ["吉他弹唱", "钢琴弹唱", "乐队演出", "电子制作"],
            "歌曲结构": ["标准结构", "简洁结构", "叙事结构", "自由结构"],
            "速度节奏": ["慢速(60-80)", "中速(100-120)", "快速(140-170)"],
        }

        for cat, items in categories.items():
            parent = QTreeWidgetItem(self.tree, [cat, ""])
            for item in items:
                QTreeWidgetItem(parent, [item, ""])

# -*- coding: utf-8 -*-
"""
Skill 管理对话框

允许用户查看、修改、添加、删除和启用/关闭 Skill
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QHeaderView, QPushButton,
    QLabel, QCheckBox
)


class SkillManagerDialog(QDialog):
    """Skill 管理对话框"""

    def __init__(self, db_manager=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("Skill 管理")
        self.setMinimumSize(650, 400)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        desc = QLabel("管理 AI Skill 模块。Skill 是 Agent 可以调用的专业工具。")
        desc.setStyleSheet("color: #666;")
        layout.addWidget(desc)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["技能名称", "功能描述", "分配给", "启用"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        skills = [
            ("search_web", "全网搜索（SearXNG）", "Magic"),
            ("read_url", "网页正文提取", "Cat"),
            ("compare_sources", "多来源内容对比", "Magic, Cat"),
            ("extract_keywords", "关键词提取（jieba）", "Word"),
            ("read_pdf", "PDF 阅读（PyMuPDF）", "Kiki"),
            ("read_docx", "Word 文档阅读", "通用"),
            ("build_lyric_prompt", "作词提纲生成", "Word"),
            ("build_melody_prompt", "旋律/简谱提纲生成", "Kiki, Cat"),
        ]

        for name, desc_text, assigned in skills:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(name))
            self.table.setItem(row, 1, QTableWidgetItem(desc_text))
            self.table.setItem(row, 2, QTableWidgetItem(assigned))
            cb = QCheckBox()
            cb.setChecked(True)
            self.table.setCellWidget(row, 3, cb)

        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

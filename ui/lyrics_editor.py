# -*- coding: utf-8 -*-
"""
MagicMusic 歌词编辑器

提供歌词的查看、编辑和基本格式化功能
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QPushButton, QLabel, QComboBox, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont


class LyricsEditor(QWidget):
    """歌词编辑器组件"""

    # 信号：歌词已修改
    lyrics_changed = pyqtSignal(str)

    def __init__(self, db_manager=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.project_id = None
        self._init_ui()

    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)

        # === 工具栏 ===
        toolbar = QHBoxLayout()

        title_label = QLabel("📝 歌词编辑器")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        toolbar.addWidget(title_label)

        toolbar.addStretch()

        # 歌曲结构模板
        struct_combo = QComboBox()
        struct_combo.addItems([
            "标准结构 (V-C-V-C-B-C)",
            "简洁结构 (V-C-V-C)",
            "叙事结构 (V1-V2-V3)",
            "自由结构",
        ])
        toolbar.addWidget(QLabel("结构模板："))
        toolbar.addWidget(struct_combo)

        # 保存按钮
        save_btn = QPushButton("💾 保存")
        save_btn.setStyleSheet(
            "QPushButton { background-color: #4caf50; color: white; "
            "border: none; border-radius: 4px; padding: 6px 16px; }"
            "QPushButton:hover { background-color: #388e3c; }"
        )
        save_btn.clicked.connect(self._save_lyrics)
        toolbar.addWidget(save_btn)

        # 导出按钮
        export_btn = QPushButton("📤 导出 TXT")
        export_btn.clicked.connect(self._export_txt)
        toolbar.addWidget(export_btn)

        layout.addLayout(toolbar)

        # === 编辑区 ===
        self.editor = QTextEdit()
        self.editor.setPlaceholderText(
            "歌词将在此处显示...\n\n"
            "你可以在对话面板中与 AI 协作创作歌词，\n"
            "生成的歌词会自动显示在这里。\n\n"
            "你也可以直接在此编辑修改。"
        )
        self.editor.setFont(QFont("Microsoft YaHei", 13))
        self.editor.setStyleSheet(
            "QTextEdit { border: 1px solid #ddd; border-radius: 8px; "
            "padding: 16px; line-height: 1.8; }"
        )
        layout.addWidget(self.editor, stretch=1)

        # === 底部状态栏 ===
        status = QHBoxLayout()
        self.char_count = QLabel("字数：0")
        self.char_count.setStyleSheet("color: #999; font-size: 11px;")
        status.addWidget(self.char_count)
        status.addStretch()
        layout.addLayout(status)

        # 监听编辑器文本变化
        self.editor.textChanged.connect(self._on_text_changed)

    def _on_text_changed(self):
        """文本变化时更新字数统计"""
        text = self.editor.toPlainText()
        self.char_count.setText(f"字数：{len(text)}")

    def set_lyrics(self, lyrics: str):
        """设置歌词内容"""
        self.editor.setPlainText(lyrics)

    def get_lyrics(self) -> str:
        """获取当前歌词"""
        return self.editor.toPlainText()

    def _save_lyrics(self):
        """保存歌词到数据库"""
        if self.db_manager and self.project_id:
            try:
                lyrics = self.get_lyrics()
                self.db_manager.update(
                    "projects",
                    {"confirmed": f'{{"lyrics": "{lyrics}"}}'}, # 简化存储
                    {"project_id": self.project_id}
                )
                QMessageBox.information(self, "保存成功", "歌词已保存！")
            except Exception as e:
                QMessageBox.warning(self, "保存失败", f"保存歌词时出错：{e}")
        else:
            QMessageBox.warning(self, "提示", "请先选择一个项目")

    def _export_txt(self):
        """导出歌词为 TXT"""
        lyrics = self.get_lyrics()
        if not lyrics.strip():
            QMessageBox.warning(self, "提示", "没有可导出的歌词内容")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "导出歌词", "lyrics.txt", "文本文件 (*.txt)"
        )
        if path:
            from core.export_engine import ExportEngine
            ExportEngine.export_lyrics_txt(lyrics, path)
            QMessageBox.information(self, "导出成功", f"歌词已导出到：\n{path}")

    def load_project(self, project_id: str):
        """加载项目歌词"""
        self.project_id = project_id

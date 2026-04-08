# -*- coding: utf-8 -*-
"""
MagicMusic 导出面板

统一管理所有格式的导出操作
"""

from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QPushButton, QLabel, QFileDialog, QMessageBox,
    QLineEdit, QFormLayout
)
from PyQt6.QtCore import Qt


class ExportPanel(QWidget):
    """导出面板组件"""

    def __init__(self, db_manager=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.project_id = None
        self._init_ui()

    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        # 标题
        title = QLabel("📦 导出作品")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("选择要导出的内容和格式，文件将保存到指定位置。")
        desc.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(desc)

        # === 导出选项 ===

        # 歌词导出
        lyrics_group = QGroupBox("📝 歌词导出")
        lyrics_layout = QVBoxLayout(lyrics_group)
        lyrics_desc = QLabel("将歌词导出为纯文本文件 (.txt)")
        lyrics_layout.addWidget(lyrics_desc)
        lyrics_btn = QPushButton("导出歌词 TXT")
        lyrics_btn.setStyleSheet(
            "QPushButton { background-color: #2196f3; color: white; "
            "border: none; border-radius: 4px; padding: 10px 20px; font-size: 14px; }"
            "QPushButton:hover { background-color: #1976d2; }"
        )
        lyrics_btn.clicked.connect(self._export_lyrics)
        lyrics_layout.addWidget(lyrics_btn)
        layout.addWidget(lyrics_group)

        # 简谱导出
        score_group = QGroupBox("🎵 简谱导出")
        score_layout = QVBoxLayout(score_group)
        score_desc = QLabel("将简谱导出为 PDF 文件，含标题和排版")
        score_layout.addWidget(score_desc)
        score_btn = QPushButton("导出简谱 PDF")
        score_btn.setStyleSheet(
            "QPushButton { background-color: #ff9800; color: white; "
            "border: none; border-radius: 4px; padding: 10px 20px; font-size: 14px; }"
            "QPushButton:hover { background-color: #f57c00; }"
        )
        score_btn.clicked.connect(self._export_score)
        score_layout.addWidget(score_btn)
        layout.addWidget(score_group)

        # 音频导出
        audio_group = QGroupBox("🎸 音频导出")
        audio_layout = QVBoxLayout(audio_group)
        audio_desc = QLabel("将编曲生成的音频导出为 WAV 文件（需要先完成编曲）")
        audio_layout.addWidget(audio_desc)
        audio_btn = QPushButton("导出音频 WAV")
        audio_btn.setStyleSheet(
            "QPushButton { background-color: #4caf50; color: white; "
            "border: none; border-radius: 4px; padding: 10px 20px; font-size: 14px; }"
            "QPushButton:hover { background-color: #388e3c; }"
        )
        audio_btn.clicked.connect(self._export_audio)
        audio_layout.addWidget(audio_btn)
        layout.addWidget(audio_group)

        layout.addStretch()

    def _export_lyrics(self):
        """导出歌词"""
        # 从主窗口获取歌词编辑器内容
        main_window = self.window()
        if hasattr(main_window, 'lyrics_editor'):
            lyrics = main_window.lyrics_editor.get_lyrics()
            if not lyrics.strip():
                QMessageBox.warning(self, "提示", "没有可导出的歌词内容")
                return

            path, _ = QFileDialog.getSaveFileName(
                self, "导出歌词", "lyrics.txt", "文本文件 (*.txt)"
            )
            if path:
                from core.export_engine import ExportEngine
                ExportEngine.export_lyrics_txt(lyrics, path)
                QMessageBox.information(self, "成功", f"歌词已导出到：\n{path}")

    def _export_score(self):
        """导出简谱"""
        main_window = self.window()
        if hasattr(main_window, 'score_viewer'):
            score = main_window.score_viewer.get_score()
            if not score.strip():
                QMessageBox.warning(self, "提示", "没有可导出的简谱内容")
                return

            path, _ = QFileDialog.getSaveFileName(
                self, "导出简谱", "score.pdf", "PDF 文件 (*.pdf)"
            )
            if path:
                try:
                    from core.export_engine import ExportEngine
                    ExportEngine.export_score_pdf(score, path, title="MagicMusic 简谱")
                    QMessageBox.information(self, "成功", f"简谱已导出到：\n{path}")
                except Exception as e:
                    QMessageBox.warning(self, "错误", f"导出失败：{e}")

    def _export_audio(self):
        """导出音频"""
        QMessageBox.information(
            self, "提示",
            "音频导出功能需要先完成编曲流程。\n"
            "请在对话面板中与 Cat（编曲人）协作完成编曲后再导出。"
        )

    def load_project(self, project_id: str):
        """加载项目"""
        self.project_id = project_id

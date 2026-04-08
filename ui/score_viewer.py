# -*- coding: utf-8 -*-
"""
MagicMusic 简谱查看器

显示和编辑数字简谱，支持导出 PDF
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QPushButton, QLabel, QComboBox, QFileDialog,
    QMessageBox, QGroupBox, QFormLayout, QSpinBox
)
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont


class ScoreViewer(QWidget):
    """简谱查看器组件"""

    score_changed = pyqtSignal(str)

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

        title_label = QLabel("🎵 简谱查看器")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        toolbar.addWidget(title_label)

        toolbar.addStretch()

        # 音乐参数
        toolbar.addWidget(QLabel("调性："))
        self.key_combo = QComboBox()
        self.key_combo.addItems(["C", "D", "E", "F", "G", "A", "B",
                                  "Cm", "Dm", "Em", "Fm", "Gm", "Am", "Bm"])
        toolbar.addWidget(self.key_combo)

        toolbar.addWidget(QLabel("BPM："))
        self.bpm_spin = QSpinBox()
        self.bpm_spin.setRange(40, 240)
        self.bpm_spin.setValue(120)
        toolbar.addWidget(self.bpm_spin)

        # 导出 PDF
        export_btn = QPushButton("📄 导出 PDF")
        export_btn.setStyleSheet(
            "QPushButton { background-color: #ff9800; color: white; "
            "border: none; border-radius: 4px; padding: 6px 16px; }"
            "QPushButton:hover { background-color: #f57c00; }"
        )
        export_btn.clicked.connect(self._export_pdf)
        toolbar.addWidget(export_btn)

        layout.addLayout(toolbar)

        # === 简谱显示/编辑区 ===
        self.score_edit = QTextEdit()
        self.score_edit.setPlaceholderText(
            "简谱将在此处显示...\n\n"
            "格式说明：\n"
            "  1234567 = do re mi fa sol la si\n"
            "  - = 延长音\n"
            "  0 = 休止符\n"
            "  | = 小节线\n\n"
            "在对话面板中与 Kiki 协作生成简谱。"
        )
        self.score_edit.setFont(QFont("Consolas", 14))
        self.score_edit.setStyleSheet(
            "QTextEdit { border: 1px solid #ddd; border-radius: 8px; "
            "padding: 16px; background-color: #fffef5; }"
        )
        layout.addWidget(self.score_edit, stretch=1)

    def set_score(self, score: str):
        """设置简谱内容"""
        self.score_edit.setPlainText(score)

    def get_score(self) -> str:
        """获取当前简谱"""
        return self.score_edit.toPlainText()

    def _export_pdf(self):
        """导出简谱为 PDF"""
        score = self.get_score()
        if not score.strip():
            QMessageBox.warning(self, "提示", "没有可导出的简谱内容")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "导出简谱 PDF", "score.pdf", "PDF 文件 (*.pdf)"
        )
        if path:
            try:
                from core.export_engine import ExportEngine
                ExportEngine.export_score_pdf(
                    score=score,
                    output_path=path,
                    title="MagicMusic 简谱",
                    author="MagicMusic AI",
                )
                QMessageBox.information(self, "导出成功", f"简谱已导出到：\n{path}")
            except Exception as e:
                QMessageBox.warning(self, "导出失败", f"导出 PDF 时出错：{e}")

    def load_project(self, project_id: str):
        """加载项目简谱"""
        self.project_id = project_id

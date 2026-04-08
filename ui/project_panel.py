# -*- coding: utf-8 -*-
"""
MagicMusic 项目管理面板
管理音乐创作项目的创建、列表、选择和删除
"""

from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QListWidgetItem, QPushButton, QLabel, QLineEdit,
    QDialog, QFormLayout, QTextEdit, QComboBox,
    QMessageBox, QMenu
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QAction


class NewProjectDialog(QDialog):
    """
    新建项目对话框
    用于输入新项目的基本信息
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("新建音乐项目")
        self.setMinimumWidth(400)

        layout = QFormLayout(self)

        # 项目标题
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("例如：夏日海边")
        layout.addRow("项目标题：", self.title_edit)

        # 项目描述
        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText(
            "简要描述你想创作的音乐...\n"
            "例如：一首关于夏天海边的民谣，温暖治愈的感觉"
        )
        self.desc_edit.setMaximumHeight(100)
        layout.addRow("项目描述：", self.desc_edit)

        # 音乐风格
        self.genre_combo = QComboBox()
        self.genre_combo.addItems([
            "流行", "摇滚", "民谣", "电子", "嘻哈",
            "R&B", "爵士", "古典", "中国风", "其他"
        ])
        layout.addRow("音乐风格：", self.genre_combo)

        # 按钮
        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        create_btn = QPushButton("创建项目")
        create_btn.setStyleSheet(
            "QPushButton {"
            "  background-color: #1976d2; color: white;"
            "  border: none; border-radius: 4px; padding: 8px 16px;"
            "}"
            "QPushButton:hover { background-color: #1565c0; }"
        )
        create_btn.clicked.connect(self.accept)
        btn_layout.addWidget(create_btn)

        layout.addRow(btn_layout)

    def get_project_data(self) -> dict:
        """获取项目数据"""
        return {
            "title": self.title_edit.text().strip(),
            "description": self.desc_edit.toPlainText().strip(),
            "genre": self.genre_combo.currentText(),
            "created_at": datetime.now().isoformat(),
        }


class ProjectPanel(QWidget):
    """
    项目管理面板
    显示项目列表，支持创建、选择、删除项目
    """

    # 信号：项目被选中
    project_selected = pyqtSignal(str)

    def __init__(self, db_manager=None, parent=None):
        """
        初始化项目面板

        参数:
            db_manager: 数据库管理器
        """
        super().__init__(parent)
        self.db_manager = db_manager
        self._init_ui()
        self._load_projects()

    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # === 标题栏 ===
        header = QWidget()
        header.setStyleSheet(
            "background-color: #fafafa; border-bottom: 1px solid #e0e0e0;"
        )
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 10, 12, 10)

        title_label = QLabel("📁 我的项目")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        # 新建按钮
        new_btn = QPushButton("+")
        new_btn.setFixedSize(28, 28)
        new_btn.setStyleSheet(
            "QPushButton {"
            "  background-color: #1976d2; color: white;"
            "  border: none; border-radius: 14px;"
            "  font-size: 16px; font-weight: bold;"
            "}"
            "QPushButton:hover { background-color: #1565c0; }"
        )
        new_btn.setToolTip("新建项目")
        new_btn.clicked.connect(self.create_new_project)
        header_layout.addWidget(new_btn)

        layout.addWidget(header)

        # === 搜索框 ===
        search_widget = QWidget()
        search_layout = QHBoxLayout(search_widget)
        search_layout.setContentsMargins(8, 8, 8, 8)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索项目...")
        self.search_edit.setStyleSheet(
            "QLineEdit {"
            "  border: 1px solid #ddd; border-radius: 4px;"
            "  padding: 6px 8px; font-size: 12px;"
            "}"
        )
        self.search_edit.textChanged.connect(self._on_search)
        search_layout.addWidget(self.search_edit)

        layout.addWidget(search_widget)

        # === 项目列表 ===
        self.project_list = QListWidget()
        self.project_list.setStyleSheet(
            "QListWidget {"
            "  border: none; background-color: white;"
            "}"
            "QListWidget::item {"
            "  padding: 12px; border-bottom: 1px solid #f0f0f0;"
            "}"
            "QListWidget::item:selected {"
            "  background-color: #e3f2fd; color: #1565c0;"
            "}"
            "QListWidget::item:hover {"
            "  background-color: #f5f5f5;"
            "}"
        )
        self.project_list.itemClicked.connect(self._on_project_clicked)
        self.project_list.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.project_list.customContextMenuRequested.connect(
            self._show_context_menu
        )
        layout.addWidget(self.project_list, stretch=1)

        # === 底部：项目统计 ===
        footer = QWidget()
        footer.setStyleSheet(
            "background-color: #fafafa; border-top: 1px solid #e0e0e0;"
        )
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(12, 6, 12, 6)

        self.count_label = QLabel("共 0 个项目")
        self.count_label.setStyleSheet("color: #999; font-size: 11px;")
        footer_layout.addWidget(self.count_label)

        layout.addWidget(footer)

    def _load_projects(self):
        """从数据库加载项目列表"""
        self.project_list.clear()

        if self.db_manager:
            try:
                projects = self.db_manager.get_all_projects()
                for project in projects:
                    self._add_project_item(project)
                self.count_label.setText(f"共 {len(projects)} 个项目")
            except Exception:
                self.count_label.setText("加载失败")
        else:
            # 数据库未初始化，显示示例项目
            sample = {
                "id": "demo_001",
                "title": "示例项目 - 夏日海边",
                "genre": "民谣",
                "created_at": datetime.now().isoformat(),
            }
            self._add_project_item(sample)
            self.count_label.setText("共 1 个项目（演示）")

    def _add_project_item(self, project: dict):
        """
        添加一个项目到列表

        参数:
            project: 项目数据字典
        """
        title = project.get("title", "未命名项目")
        genre = project.get("genre", "")
        created = project.get("created_at", "")

        # 格式化显示文本
        display_text = f"{title}\n🎵 {genre}  •  {created[:10] if created else ''}"

        item = QListWidgetItem(display_text)
        item.setData(Qt.ItemDataRole.UserRole, project.get("id", ""))
        self.project_list.addItem(item)

    def _on_project_clicked(self, item: QListWidgetItem):
        """项目被点击时发送选中信号"""
        project_id = item.data(Qt.ItemDataRole.UserRole)
        if project_id:
            self.project_selected.emit(str(project_id))

    def _on_search(self, text: str):
        """搜索项目"""
        for i in range(self.project_list.count()):
            item = self.project_list.item(i)
            item.setHidden(
                text.lower() not in item.text().lower()
            )

    def _show_context_menu(self, position):
        """显示右键菜单"""
        item = self.project_list.itemAt(position)
        if not item:
            return

        menu = QMenu(self)

        # 删除项目
        delete_action = QAction("🗑 删除项目", self)
        delete_action.triggered.connect(
            lambda: self._delete_project(item)
        )
        menu.addAction(delete_action)

        menu.exec(self.project_list.mapToGlobal(position))

    def _delete_project(self, item: QListWidgetItem):
        """删除项目"""
        project_id = item.data(Qt.ItemDataRole.UserRole)
        title = item.text().split("\n")[0]

        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除项目「{title}」吗？\n此操作不可恢复。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.db_manager:
                try:
                    self.db_manager.delete_project(project_id)
                except Exception:
                    pass
            row = self.project_list.row(item)
            self.project_list.takeItem(row)
            self._update_count()

    def _update_count(self):
        """更新项目计数"""
        count = self.project_list.count()
        self.count_label.setText(f"共 {count} 个项目")

    def create_new_project(self):
        """创建新项目"""
        dialog = NewProjectDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_project_data()
            if not data["title"]:
                QMessageBox.warning(self, "提示", "请输入项目标题")
                return

            # 保存到数据库
            project_id = None
            if self.db_manager:
                try:
                    project_id = self.db_manager.create_project(data)
                    data["id"] = project_id
                except Exception as e:
                    QMessageBox.warning(self, "错误", f"创建项目失败：{e}")
                    return
            else:
                # 临时 ID
                data["id"] = f"proj_{datetime.now().strftime('%Y%m%d%H%M%S')}"
                project_id = data["id"]

            # 添加到列表并选中
            self._add_project_item(data)
            self._update_count()

            # 选中新创建的项目
            last_item = self.project_list.item(self.project_list.count() - 1)
            self.project_list.setCurrentItem(last_item)
            self.project_selected.emit(str(project_id))

    def show_project_list(self):
        """刷新并显示项目列表"""
        self._load_projects()

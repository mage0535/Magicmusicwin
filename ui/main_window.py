# -*- coding: utf-8 -*-
"""
MagicMusic 主窗口
应用程序的主界面框架，整合所有面板和功能模块
"""

from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QSplitter,
    QTabWidget,
    QToolBar,
    QStatusBar,
    QMenuBar,
    QMenu,
    QMessageBox,
    QLabel,
    QPushButton,
    QFileDialog,
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QFont

from ui.chat_panel import ChatPanel
from ui.project_panel import ProjectPanel
from ui.lyrics_editor import LyricsEditor
from ui.score_viewer import ScoreViewer
from ui.export_panel import ExportPanel


class MainWindow(QMainWindow):
    """
    MagicMusic 主窗口类

    布局结构：
    ┌──────────────────────────────────────────────┐
    │                   菜单栏                      │
    ├──────────────────────────────────────────────┤
    │                   工具栏                      │
    ├────────────┬─────────────────────────────────┤
    │            │                                  │
    │  项目面板   │        工作区（标签页）            │
    │            │  ┌─────┬──────┬──────┬──────┐   │
    │            │  │对话  │歌词  │简谱  │导出  │   │
    │            │  └─────┴──────┴──────┴──────┘   │
    │            │                                  │
    ├────────────┴─────────────────────────────────┤
    │                   状态栏                      │
    └──────────────────────────────────────────────┘
    """

    # 自定义信号：项目切换
    project_changed = pyqtSignal(str)

    def __init__(self, db_manager=None, ai_router=None, orchestrator=None):
        """
        初始化主窗口

        参数:
            db_manager: 数据库管理器实例
            ai_router: AI 服务路由实例
            orchestrator: Agent 调度器实例
        """
        super().__init__()

        # 保存核心组件引用
        self.db_manager = db_manager
        self.ai_router = ai_router
        self.orchestrator = orchestrator

        # 当前项目 ID
        self.current_project_id = None

        # 初始化界面
        self._init_ui()
        self._init_menubar()
        self._init_toolbar()
        self._init_statusbar()
        self._connect_signals()

    def _init_ui(self):
        """初始化主界面布局"""
        # 设置窗口基本属性
        self.setWindowTitle("MagicMusic - AI 智能音乐创作")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)

        # 设置全局字体
        font = QFont("Microsoft YaHei", 10)
        self.setFont(font)

        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局：水平分割
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # 创建分割器
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(self.splitter)

        # === 左侧：项目管理面板 ===
        self.project_panel = ProjectPanel(db_manager=self.db_manager)
        self.project_panel.setMinimumWidth(250)
        self.project_panel.setMaximumWidth(400)
        self.splitter.addWidget(self.project_panel)

        # === 右侧：工作区标签页 ===
        self.workspace = QTabWidget()
        self.workspace.setTabPosition(QTabWidget.TabPosition.North)
        self.workspace.setDocumentMode(True)
        self.splitter.addWidget(self.workspace)

        # 对话面板（与 Magic 交互）
        self.chat_panel = ChatPanel(
            ai_router=self.ai_router,
            orchestrator=self.orchestrator,
            db_manager=self.db_manager,
        )
        self.workspace.addTab(self.chat_panel, "💬 对话")

        # 歌词编辑器
        self.lyrics_editor = LyricsEditor(db_manager=self.db_manager)
        self.workspace.addTab(self.lyrics_editor, "📝 歌词")

        # 简谱查看器
        self.score_viewer = ScoreViewer(db_manager=self.db_manager)
        self.workspace.addTab(self.score_viewer, "🎵 歌谱")

        # 导出面板
        self.export_panel = ExportPanel(db_manager=self.db_manager)
        self.workspace.addTab(self.export_panel, "📦 导出")

        # 设置分割器初始比例（左:右 = 1:3）
        self.splitter.setSizes([300, 900])

    def _init_menubar(self):
        """初始化菜单栏"""
        menubar = self.menuBar()

        # === 文件菜单 ===
        file_menu = menubar.addMenu("文件(&F)")

        # 新建项目
        new_action = QAction("新建项目(&N)", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self._on_new_project)
        file_menu.addAction(new_action)

        # 打开项目（从列表）
        open_action = QAction("打开项目(&O)", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._on_open_project)
        file_menu.addAction(open_action)

        file_menu.addSeparator()

        # 保存项目存档
        save_archive_action = QAction("保存项目存档(&S)...", self)
        save_archive_action.setShortcut("Ctrl+S")
        save_archive_action.triggered.connect(self._on_save_archive)
        file_menu.addAction(save_archive_action)

        # 打开项目存档
        open_archive_action = QAction("打开项目存档(&L)...", self)
        open_archive_action.setShortcut("Ctrl+Shift+O")
        open_archive_action.triggered.connect(self._on_open_archive)
        file_menu.addAction(open_archive_action)

        file_menu.addSeparator()

        # 导出
        export_action = QAction("导出(&E)...", self)
        export_action.setShortcut("Ctrl+E")
        export_action.triggered.connect(self._on_export)
        file_menu.addAction(export_action)

        file_menu.addSeparator()

        # 退出
        exit_action = QAction("退出(&Q)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # === 设置菜单 ===
        settings_menu = menubar.addMenu("设置(&S)")

        # AI 服务配置
        ai_config_action = QAction("AI 服务配置(&A)...", self)
        ai_config_action.triggered.connect(self._on_ai_config)
        settings_menu.addAction(ai_config_action)

        # Agent 管理
        agent_mgr_action = QAction("Agent 管理(&G)...", self)
        agent_mgr_action.triggered.connect(self._on_agent_manager)
        settings_menu.addAction(agent_mgr_action)

        # Skill 管理
        skill_mgr_action = QAction("Skill 管理(&K)...", self)
        skill_mgr_action.triggered.connect(self._on_skill_manager)
        settings_menu.addAction(skill_mgr_action)

        # 记忆体管理
        memory_mgr_action = QAction("记忆体管理(&M)...", self)
        memory_mgr_action.triggered.connect(self._on_memory_manager)
        settings_menu.addAction(memory_mgr_action)

        # MCP 管理
        mcp_mgr_action = QAction("MCP 管理(&C)...", self)
        mcp_mgr_action.triggered.connect(self._on_mcp_manager)
        settings_menu.addAction(mcp_mgr_action)

        settings_menu.addSeparator()

        # 音乐参数配置
        music_params_action = QAction("音乐参数配置(&P)...", self)
        music_params_action.triggered.connect(self._on_music_params)
        settings_menu.addAction(music_params_action)

        # === 帮助菜单 ===
        help_menu = menubar.addMenu("帮助(&H)")

        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)

    def _init_toolbar(self):
        """初始化工具栏"""
        toolbar = QToolBar("主工具栏")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(24, 24))
        self.addToolBar(toolbar)

        # 新建项目按钮
        new_btn = QPushButton("📁 新建项目")
        new_btn.clicked.connect(self._on_new_project)
        toolbar.addWidget(new_btn)

        toolbar.addSeparator()

        # AI 服务状态
        self.ai_status_label = QLabel("  AI 服务：未配置  ")
        self.ai_status_label.setStyleSheet("QLabel { color: #999; padding: 4px 8px; }")
        toolbar.addWidget(self.ai_status_label)

    def _init_statusbar(self):
        """初始化状态栏"""
        statusbar = self.statusBar()

        # 左侧：一般状态信息
        self.status_msg = QLabel("就绪")
        statusbar.addWidget(self.status_msg)

        # 右侧：版本信息
        version_label = QLabel("MagicMusic v0.0.1")
        statusbar.addPermanentWidget(version_label)

    def _connect_signals(self):
        """连接信号和槽"""
        # 项目面板：项目选中时通知其他面板
        self.project_panel.project_selected.connect(self._on_project_selected)

        # 对话面板：歌词生成完成时切换到歌词编辑器
        self.chat_panel.lyrics_generated.connect(self._on_lyrics_generated)

        # 对话面板：简谱生成完成时切换到简谱查看器
        self.chat_panel.score_generated.connect(self._on_score_generated)

    # ============ 槽函数 ============

    def _on_project_selected(self, project_id: str):
        """
        项目被选中时的处理

        参数:
            project_id: 项目 ID
        """
        self.current_project_id = project_id
        self.project_changed.emit(project_id)

        # 通知各面板加载项目数据（各面板独立加载，互不影响）
        panels = [
            ("对话", self.chat_panel),
            ("歌词", self.lyrics_editor),
            ("简谱", self.score_viewer),
            ("导出", self.export_panel),
        ]
        for panel_name, panel in panels:
            try:
                panel.load_project(project_id)
            except Exception as e:
                import logging

                logging.getLogger(__name__).warning(
                    "%s面板加载项目失败: %s", panel_name, e
                )

        self.status_msg.setText(f"已加载项目：{project_id}")

    def _on_lyrics_generated(self, lyrics: str):
        """歌词生成完成，切换到歌词编辑器"""
        self.lyrics_editor.set_lyrics(lyrics)
        self.workspace.setCurrentWidget(self.lyrics_editor)

    def _on_score_generated(self, score: str):
        """简谱生成完成，切换到简谱查看器"""
        self.score_viewer.set_score(score)
        self.workspace.setCurrentWidget(self.score_viewer)

    def _on_new_project(self):
        """新建项目"""
        self.project_panel.create_new_project()

    def _on_open_project(self):
        """打开项目"""
        self.project_panel.show_project_list()

    def _on_export(self):
        """导出"""
        self.workspace.setCurrentWidget(self.export_panel)

    def _on_save_archive(self):
        """保存当前项目为 YAML 存档文件"""
        if not self.current_project_id:
            QMessageBox.information(self, "提示", "请先选择一个项目。")
            return

        if not self.db_manager:
            QMessageBox.warning(self, "错误", "数据库未初始化。")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存项目存档",
            f"{self.current_project_id}.yaml",
            "YAML 文件 (*.yaml *.yml);;所有文件 (*)",
        )
        if not file_path:
            return

        try:
            import yaml

            archive = self.db_manager.export_project_archive(self.current_project_id)
            with open(file_path, "w", encoding="utf-8") as f:
                yaml.dump(
                    archive,
                    f,
                    allow_unicode=True,
                    default_flow_style=False,
                    sort_keys=False,
                )
            self.status_msg.setText(f"项目存档已保存：{file_path}")
            QMessageBox.information(
                self, "保存成功", f"项目存档已保存到：\n{file_path}"
            )
        except Exception as e:
            import logging

            logging.getLogger(__name__).error("保存存档失败: %s", e)
            QMessageBox.critical(self, "保存失败", f"保存出错：{e}")

    def _on_open_archive(self):
        """从 YAML 存档文件恢复项目"""
        if not self.db_manager:
            QMessageBox.warning(self, "错误", "数据库未初始化。")
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "打开项目存档",
            "",
            "YAML 文件 (*.yaml *.yml);;所有文件 (*)",
        )
        if not file_path:
            return

        try:
            import yaml

            with open(file_path, "r", encoding="utf-8") as f:
                archive = yaml.safe_load(f)

            if not isinstance(archive, dict) or not archive.get("magic_music_archive"):
                QMessageBox.warning(
                    self, "导入失败", "所选文件不是有效的 MagicMusic 项目存档。"
                )
                return

            # 确认导入
            project_data = archive.get("project", {})
            title = project_data.get("title", "未命名")
            project_id = project_data.get("project_id", "")
            chat_count = len(archive.get("chat_history", []))

            reply = QMessageBox.question(
                self,
                "确认导入",
                f"即将导入项目存档：\n\n"
                f"项目：{title}\n"
                f"ID：{project_id}\n"
                f"对话记录：{chat_count} 条\n\n"
                f"如果已有同 ID 项目，将被覆盖。是否继续？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

            imported_id = self.db_manager.import_project_archive(archive)

            # 刷新项目列表并选中导入的项目
            self.project_panel._load_projects()
            self._on_project_selected(imported_id)

            self.status_msg.setText(f"项目已导入：{title}")
            QMessageBox.information(
                self, "导入成功", f"项目「{title}」已成功导入，对话历史已恢复。"
            )
        except Exception as e:
            import logging

            logging.getLogger(__name__).error("导入存档失败: %s", e)
            QMessageBox.critical(self, "导入失败", f"导入出错：{e}")

    def _on_ai_config(self):
        """打开 AI 服务配置"""
        from ui.admin.api_config import APIConfigDialog

        dialog = APIConfigDialog(self.db_manager, parent=self)
        dialog.exec()

    def _on_agent_manager(self):
        """打开 Agent 管理"""
        from ui.admin.agent_manager import AgentManagerDialog

        dialog = AgentManagerDialog(
            db_manager=self.db_manager,
            orchestrator=self.orchestrator,
            parent=self,
        )
        dialog.exec()

    def _on_skill_manager(self):
        """打开 Skill 管理"""
        from ui.admin.skill_manager import SkillManagerDialog

        dialog = SkillManagerDialog(self.db_manager, parent=self)
        dialog.exec()

    def _on_memory_manager(self):
        """打开记忆体管理"""
        from ui.admin.memory_manager import MemoryManagerDialog

        dialog = MemoryManagerDialog(self.db_manager, parent=self)
        dialog.exec()

    def _on_mcp_manager(self):
        """打开 MCP 管理"""
        from ui.admin.mcp_manager import MCPManagerDialog
        from mcp.manager import MCPManager

        dialog = MCPManagerDialog(parent=self)
        dialog.exec()

    def _on_music_params(self):
        """打开音乐参数配置"""
        from ui.admin.music_params import MusicParamsDialog

        dialog = MusicParamsDialog(parent=self)
        dialog.exec()

    def _on_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self,
            "关于 MagicMusic",
            "<h2>MagicMusic</h2>"
            "<p>版本：1.0.0</p>"
            "<p>AI 智能音乐创作桌面应用</p>"
            "<p>通过多 Agent 协作完成作词、作谱、编曲全流程</p>"
            "<br>"
            "<p>开发团队：Magic&Kiki</p>"
            "<p>技术栈：Python + PyQt6</p>",
        )

    def update_ai_status(self, connected: bool, provider: str = ""):
        """
        更新 AI 服务状态显示

        参数:
            connected: 是否已连接
            provider: 服务商名称
        """
        if connected:
            self.ai_status_label.setText(f"  AI 服务：{provider} ✓  ")
            self.ai_status_label.setStyleSheet(
                "QLabel { color: #27ae60; padding: 4px 8px; font-weight: bold; }"
            )
        else:
            self.ai_status_label.setText("  AI 服务：未配置  ")
            self.ai_status_label.setStyleSheet(
                "QLabel { color: #e74c3c; padding: 4px 8px; }"
            )

    def closeEvent(self, event):
        """
        窗口关闭事件处理
        保存状态并确认退出
        """
        reply = QMessageBox.question(
            self,
            "确认退出",
            "确定要退出 MagicMusic 吗？\n未保存的更改将会丢失。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            # 关闭数据库连接
            if self.db_manager:
                self.db_manager.close()
            event.accept()
        else:
            event.ignore()

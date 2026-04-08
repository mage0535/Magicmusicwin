# -*- coding: utf-8 -*-
"""
Agent 管理对话框

功能：
- 左侧 Agent 列表（名称、角色、启用状态）
- 右侧属性编辑面板（通用默认属性模板的所有字段）
- 底部按钮栏：添加 / 删除 / 导入 / 导出 / 保存
- 编辑操作仅修改内存副本，点击保存后才写入数据库
- 导入/导出 YAML 功能
"""

import copy
import logging
from pathlib import Path

import yaml
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QLabel,
    QLineEdit,
    QTextEdit,
    QSpinBox,
    QCheckBox,
    QFormLayout,
    QGroupBox,
    QMessageBox,
    QSplitter,
    QWidget,
    QScrollArea,
    QFileDialog,
    QTabWidget,
    QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from agents.base_agent import (
    BaseAgent,
    AGENT_TYPE_DIRECTOR,
    AGENT_TYPE_LYRICIST,
    AGENT_TYPE_SCORER,
    AGENT_TYPE_ARRANGER,
    AGENT_TYPE_CUSTOM,
)

logger = logging.getLogger(__name__)

# Agent 类型选项
AGENT_TYPE_OPTIONS = [
    (AGENT_TYPE_DIRECTOR, "音乐总监 (director)"),
    (AGENT_TYPE_LYRICIST, "作词人 (lyricist)"),
    (AGENT_TYPE_SCORER, "作谱人 (scorer)"),
    (AGENT_TYPE_ARRANGER, "编曲人 (arranger)"),
    (AGENT_TYPE_CUSTOM, "自定义 (custom)"),
]

# 默认 agents 目录
_AGENTS_DIR = Path(__file__).resolve().parent.parent.parent / "agents" / "defaults"


class AgentManagerDialog(QDialog):
    """Agent 管理对话框"""

    # 信号：Agent 配置已保存（通知外部重载）
    agents_saved = pyqtSignal()

    def __init__(self, db_manager=None, orchestrator=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.orchestrator = orchestrator
        self.setWindowTitle("Agent 管理")
        self.setMinimumSize(1000, 700)
        self.resize(1100, 750)

        # 内存中的 Agent 数据副本（编辑操作只修改此副本）
        self._agents_data: list[dict] = []
        # 是否有未保存的修改
        self._dirty = False
        # 当前选中的 Agent 索引
        self._current_index = -1

        self._init_ui()
        self._load_agents()

    # ------------------------------------------------------------------
    # UI 初始化
    # ------------------------------------------------------------------

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # 顶部描述
        desc = QLabel("管理 AI Agent 团队成员。编辑后请点击【保存】按钮使修改生效。")
        desc.setStyleSheet("color: #666; font-size: 12px; padding: 4px;")
        layout.addWidget(desc)

        # 主分割器：左侧列表 + 右侧编辑区
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter, stretch=1)

        # === 左侧：Agent 列表 ===
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        list_label = QLabel("Agent 列表")
        list_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        left_layout.addWidget(list_label)

        self.agent_list = QListWidget()
        self.agent_list.setMinimumWidth(200)
        self.agent_list.currentRowChanged.connect(self._on_agent_selected)
        left_layout.addWidget(self.agent_list)

        # 列表下方按钮
        list_btn_layout = QHBoxLayout()
        add_btn = QPushButton("+ 添加")
        add_btn.clicked.connect(self._on_add_agent)
        list_btn_layout.addWidget(add_btn)

        del_btn = QPushButton("- 删除")
        del_btn.clicked.connect(self._on_delete_agent)
        list_btn_layout.addWidget(del_btn)

        left_layout.addLayout(list_btn_layout)
        splitter.addWidget(left_widget)

        # === 右侧：属性编辑面板 ===
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        edit_label = QLabel("Agent 属性编辑")
        edit_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        right_layout.addWidget(edit_label)

        # 滚动区域包裹表单
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        form_container = QWidget()
        self.form_layout = QFormLayout(form_container)
        self.form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.form_layout.setSpacing(8)
        self.form_layout.setContentsMargins(8, 8, 8, 8)

        # --- 身份信息 ---
        self._add_section_header("身份信息")

        self.edit_name = QLineEdit()
        self.edit_name.setPlaceholderText("Agent 名称（唯一标识）")
        self.form_layout.addRow("名称:", self.edit_name)

        self.edit_role = QLineEdit()
        self.edit_role.setPlaceholderText("例：音乐总监 / 专业作词人")
        self.form_layout.addRow("角色:", self.edit_role)

        self.edit_mission = QLineEdit()
        self.edit_mission.setPlaceholderText("核心使命")
        self.form_layout.addRow("使命:", self.edit_mission)

        # Agent 类型下拉
        from PyQt6.QtWidgets import QComboBox

        self.edit_type = QComboBox()
        for type_val, type_label in AGENT_TYPE_OPTIONS:
            self.edit_type.addItem(type_label, type_val)
        self.form_layout.addRow("类型:", self.edit_type)

        # --- 人设信息 ---
        self._add_section_header("人设信息")

        self.edit_background = QTextEdit()
        self.edit_background.setMaximumHeight(60)
        self.edit_background.setPlaceholderText("背景设定")
        self.form_layout.addRow("背景:", self.edit_background)

        self.edit_personality = QLineEdit()
        self.edit_personality.setPlaceholderText("性格特征，用顿号分隔")
        self.form_layout.addRow("性格:", self.edit_personality)

        self.edit_expertise = QTextEdit()
        self.edit_expertise.setMaximumHeight(50)
        self.edit_expertise.setPlaceholderText("专业能力，每行一项")
        self.form_layout.addRow("专业能力:", self.edit_expertise)

        self.edit_style = QLineEdit()
        self.edit_style.setPlaceholderText("表达风格")
        self.form_layout.addRow("表达风格:", self.edit_style)

        self.edit_strengths = QTextEdit()
        self.edit_strengths.setMaximumHeight(50)
        self.edit_strengths.setPlaceholderText("擅长项，每行一项")
        self.form_layout.addRow("擅长项:", self.edit_strengths)

        self.edit_limits = QTextEdit()
        self.edit_limits.setMaximumHeight(50)
        self.edit_limits.setPlaceholderText("工作边界，每行一项")
        self.form_layout.addRow("工作边界:", self.edit_limits)

        # --- 协作设置 ---
        self._add_section_header("协作设置")

        self.edit_priority = QSpinBox()
        self.edit_priority.setRange(0, 200)
        self.edit_priority.setValue(50)
        self.edit_priority.setToolTip("数字越大优先级越高，音乐总监建议 100")
        self.form_layout.addRow("决策优先级:", self.edit_priority)

        self.edit_quality = QTextEdit()
        self.edit_quality.setMaximumHeight(50)
        self.edit_quality.setPlaceholderText("质量标准，每行一项")
        self.form_layout.addRow("质量标准:", self.edit_quality)

        self.edit_skills = QLineEdit()
        self.edit_skills.setPlaceholderText(
            "分配的 Skill，逗号分隔（如 search_web, compare_sources）"
        )
        self.form_layout.addRow("分配技能:", self.edit_skills)

        self.edit_enabled = QCheckBox("启用此 Agent")
        self.edit_enabled.setChecked(True)
        self.form_layout.addRow("", self.edit_enabled)

        scroll.setWidget(form_container)
        right_layout.addWidget(scroll)
        splitter.addWidget(right_widget)

        # 分割比例
        splitter.setSizes([250, 750])

        # === 底部按钮栏 ===
        btn_layout = QHBoxLayout()

        import_btn = QPushButton("导入 YAML")
        import_btn.setToolTip("从 YAML 文件导入 Agent 配置（需点保存生效）")
        import_btn.clicked.connect(self._on_import)
        btn_layout.addWidget(import_btn)

        export_btn = QPushButton("导出 YAML")
        export_btn.setToolTip("将选中 Agent 导出为 YAML 文件")
        export_btn.clicked.connect(self._on_export)
        btn_layout.addWidget(export_btn)

        export_all_btn = QPushButton("导出全部")
        export_all_btn.setToolTip("将所有 Agent 导出为 YAML 文件")
        export_all_btn.clicked.connect(self._on_export_all)
        btn_layout.addWidget(export_all_btn)

        btn_layout.addStretch()

        # 保存按钮（醒目样式）
        save_btn = QPushButton("  保存  ")
        save_btn.setStyleSheet(
            "QPushButton {"
            "  background-color: #1976d2; color: white;"
            "  border: none; border-radius: 6px;"
            "  padding: 8px 24px; font-size: 14px; font-weight: bold;"
            "}"
            "QPushButton:hover { background-color: #1565c0; }"
        )
        save_btn.clicked.connect(self._on_save)
        btn_layout.addWidget(save_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self._on_close)
        btn_layout.addWidget(close_btn)

        # MCP 管理按钮
        mcp_btn = QPushButton("MCP 管理")
        mcp_btn.setToolTip("打开 MCP 管理器")
        mcp_btn.clicked.connect(self._open_mcp_manager)
        btn_layout.addWidget(mcp_btn)

        layout.addLayout(btn_layout)

    def _add_section_header(self, text: str):
        """在表单中添加分节标题"""
        label = QLabel(f"── {text} ──")
        label.setStyleSheet(
            "color: #1976d2; font-weight: bold; font-size: 12px;padding: 6px 0 2px 0;"
        )
        self.form_layout.addRow(label)

    # ------------------------------------------------------------------
    # 数据加载
    # ------------------------------------------------------------------

    def _load_agents(self):
        """从数据库加载 Agent 数据到内存副本"""
        self._agents_data = []

        if self.db_manager:
            try:
                rows = self.db_manager.get_all_agents()
                for row in rows:
                    agent = BaseAgent.from_dict(row)
                    self._agents_data.append(agent.to_dict())
            except Exception as e:
                logger.warning("加载 Agent 数据失败: %s", e)

        # 如果数据库为空，使用默认
        if not self._agents_data:
            from agents.magic import MagicAgent
            from agents.word import WordAgent
            from agents.kiki import KikiAgent
            from agents.cat import CatAgent

            for cls in (MagicAgent, WordAgent, KikiAgent, CatAgent):
                self._agents_data.append(cls().to_dict())

        self._refresh_list()
        self._dirty = False

    def _refresh_list(self):
        """刷新左侧 Agent 列表"""
        self.agent_list.blockSignals(True)
        self.agent_list.clear()
        for data in self._agents_data:
            name = data.get("name", "")
            role = data.get("role", "")
            enabled = data.get("enabled", True)
            status = "" if enabled else " [已禁用]"
            item = QListWidgetItem(f"{name} - {role}{status}")
            if not enabled:
                item.setForeground(QColor("#999"))
            self.agent_list.addItem(item)
        self.agent_list.blockSignals(False)

        # 恢复选中
        if 0 <= self._current_index < len(self._agents_data):
            self.agent_list.setCurrentRow(self._current_index)
        elif self._agents_data:
            self.agent_list.setCurrentRow(0)

    # ------------------------------------------------------------------
    # 列表选择
    # ------------------------------------------------------------------

    def _on_agent_selected(self, index: int):
        """选中 Agent 时加载其属性到编辑面板"""
        # 先保存上一个 Agent 的编辑内容
        if self._current_index >= 0:
            self._save_current_to_memory()

        self._current_index = index
        if index < 0 or index >= len(self._agents_data):
            return

        data = self._agents_data[index]
        self._populate_form(data)

    def _populate_form(self, data: dict):
        """将 Agent 数据填充到编辑表单"""
        self.edit_name.setText(data.get("name", ""))
        self.edit_role.setText(data.get("role", ""))
        self.edit_mission.setText(data.get("mission", ""))

        # 类型下拉
        agent_type = data.get("agent_type", AGENT_TYPE_CUSTOM)
        for i in range(self.edit_type.count()):
            if self.edit_type.itemData(i) == agent_type:
                self.edit_type.setCurrentIndex(i)
                break

        self.edit_background.setPlainText(data.get("background", ""))
        self.edit_personality.setText(data.get("personality", ""))
        self.edit_expertise.setPlainText("\n".join(data.get("expertise", [])))
        self.edit_style.setText(data.get("style", ""))
        self.edit_strengths.setPlainText("\n".join(data.get("strengths", [])))
        self.edit_limits.setPlainText("\n".join(data.get("limits", [])))
        self.edit_priority.setValue(data.get("decision_priority", 50))
        self.edit_quality.setPlainText("\n".join(data.get("quality_standards", [])))
        self.edit_skills.setText(", ".join(data.get("assigned_skills", [])))
        self.edit_enabled.setChecked(data.get("enabled", True))

    def _save_current_to_memory(self):
        """将当前编辑表单的内容保存回内存副本"""
        idx = self._current_index
        if idx < 0 or idx >= len(self._agents_data):
            return

        data = self._agents_data[idx]
        new_data = self._read_form()

        # 检测是否有变更
        if new_data != data:
            self._agents_data[idx] = new_data
            self._dirty = True

    def _read_form(self) -> dict:
        """读取编辑表单当前内容为字典"""
        return {
            "name": self.edit_name.text().strip(),
            "role": self.edit_role.text().strip(),
            "mission": self.edit_mission.text().strip(),
            "agent_type": self.edit_type.currentData(),
            "background": self.edit_background.toPlainText().strip(),
            "personality": self.edit_personality.text().strip(),
            "expertise": self._text_to_list(self.edit_expertise.toPlainText()),
            "style": self.edit_style.text().strip(),
            "strengths": self._text_to_list(self.edit_strengths.toPlainText()),
            "limits": self._text_to_list(self.edit_limits.toPlainText()),
            "decision_priority": self.edit_priority.value(),
            "quality_standards": self._text_to_list(self.edit_quality.toPlainText()),
            "assigned_skills": [
                s.strip() for s in self.edit_skills.text().split(",") if s.strip()
            ],
            "enabled": self.edit_enabled.isChecked(),
            "input_format": "text",
            "output_format": "text",
            "collaboration_rules": self._agents_data[self._current_index].get(
                "collaboration_rules", {}
            )
            if 0 <= self._current_index < len(self._agents_data)
            else {},
        }

    @staticmethod
    def _text_to_list(text: str) -> list[str]:
        """将多行文本转为列表（去除空行）"""
        return [line.strip() for line in text.split("\n") if line.strip()]

    # ------------------------------------------------------------------
    # 添加 / 删除
    # ------------------------------------------------------------------

    def _on_add_agent(self):
        """添加新 Agent"""
        # 先保存当前编辑
        self._save_current_to_memory()

        new_agent = {
            "name": f"NewAgent{len(self._agents_data) + 1}",
            "role": "自定义角色",
            "mission": "",
            "agent_type": AGENT_TYPE_CUSTOM,
            "background": "",
            "personality": "",
            "expertise": [],
            "style": "",
            "strengths": [],
            "limits": [],
            "decision_priority": 50,
            "quality_standards": [],
            "assigned_skills": [],
            "enabled": True,
            "input_format": "text",
            "output_format": "text",
            "collaboration_rules": {},
        }
        self._agents_data.append(new_agent)
        self._dirty = True
        self._current_index = len(self._agents_data) - 1
        self._refresh_list()
        self.agent_list.setCurrentRow(self._current_index)

    def _on_delete_agent(self):
        """删除选中的 Agent"""
        idx = self.agent_list.currentRow()
        if idx < 0 or idx >= len(self._agents_data):
            return

        name = self._agents_data[idx].get("name", "")
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除 Agent「{name}」吗？\n（点击保存后才会生效）",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._agents_data.pop(idx)
        self._dirty = True
        self._current_index = min(idx, len(self._agents_data) - 1)
        self._refresh_list()

    # ------------------------------------------------------------------
    # 保存
    # ------------------------------------------------------------------

    def _on_save(self):
        """保存所有修改到数据库"""
        # 先保存当前编辑表单
        self._save_current_to_memory()

        # 验证：名称不能为空且不能重复
        names = []
        for data in self._agents_data:
            name = data.get("name", "").strip()
            if not name:
                QMessageBox.warning(self, "验证失败", "Agent 名称不能为空。")
                return
            if name in names:
                QMessageBox.warning(
                    self, "验证失败", f"Agent 名称「{name}」重复，请修改。"
                )
                return
            names.append(name)

        if not self.db_manager:
            QMessageBox.warning(self, "错误", "数据库未初始化。")
            return

        try:
            self.db_manager.save_all_agents(self._agents_data)
            self._dirty = False

            # 通知 Orchestrator 重载
            if self.orchestrator:
                self.orchestrator.reload_agents()

            self._refresh_list()
            self.agents_saved.emit()
            QMessageBox.information(
                self,
                "保存成功",
                "Agent 配置已保存并生效。\n团队规则已根据新配置自动重建。",
            )
        except Exception as e:
            logger.error("保存 Agent 失败: %s", e)
            QMessageBox.critical(self, "保存失败", f"保存出错：{e}")

    # ------------------------------------------------------------------
    # 导入 / 导出 YAML
    # ------------------------------------------------------------------

    def _on_import(self):
        """导入 YAML 文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "导入 Agent YAML",
            str(_AGENTS_DIR),
            "YAML 文件 (*.yaml *.yml);;所有文件 (*)",
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)

            if not isinstance(data, dict) or "name" not in data:
                QMessageBox.warning(
                    self, "导入失败", "YAML 文件格式不正确，缺少 name 字段。"
                )
                return

            # 先保存当前编辑
            self._save_current_to_memory()

            # 标准化数据
            agent = BaseAgent.from_dict(data)
            agent_dict = agent.to_dict()

            # 检查是否已存在同名 Agent
            existing_idx = None
            for i, a in enumerate(self._agents_data):
                if a.get("name") == agent_dict["name"]:
                    existing_idx = i
                    break

            if existing_idx is not None:
                reply = QMessageBox.question(
                    self,
                    "同名 Agent 已存在",
                    f"Agent「{agent_dict['name']}」已存在。\n是否覆盖？（点击保存后生效）",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply == QMessageBox.StandardButton.Yes:
                    self._agents_data[existing_idx] = agent_dict
                    self._current_index = existing_idx
                else:
                    return
            else:
                self._agents_data.append(agent_dict)
                self._current_index = len(self._agents_data) - 1

            self._dirty = True
            self._refresh_list()
            self.agent_list.setCurrentRow(self._current_index)
            QMessageBox.information(
                self,
                "导入成功",
                f"已导入 Agent「{agent_dict['name']}」。\n请点击【保存】使配置生效。",
            )
        except Exception as e:
            logger.error("导入 YAML 失败: %s", e)
            QMessageBox.critical(self, "导入失败", f"导入出错：{e}")

    def _on_export(self):
        """导出选中 Agent 为 YAML"""
        # 先保存当前编辑
        self._save_current_to_memory()

        idx = self.agent_list.currentRow()
        if idx < 0 or idx >= len(self._agents_data):
            QMessageBox.information(self, "提示", "请先选择一个 Agent。")
            return

        data = self._agents_data[idx]
        name = data.get("name", "agent")
        self._export_yaml(data, name)

    def _on_export_all(self):
        """导出所有 Agent 为 YAML 文件（每个 Agent 一个文件）"""
        self._save_current_to_memory()

        if not self._agents_data:
            QMessageBox.information(self, "提示", "没有 Agent 可导出。")
            return

        dir_path = QFileDialog.getExistingDirectory(
            self, "选择导出目录", str(_AGENTS_DIR)
        )
        if not dir_path:
            return

        try:
            for data in self._agents_data:
                name = data.get("name", "agent")
                file_path = Path(dir_path) / f"{name.lower()}.yaml"
                export_data = self._prepare_export_data(data)
                with open(file_path, "w", encoding="utf-8") as f:
                    yaml.dump(
                        export_data,
                        f,
                        allow_unicode=True,
                        default_flow_style=False,
                        sort_keys=False,
                    )
            QMessageBox.information(
                self,
                "导出成功",
                f"已将 {len(self._agents_data)} 个 Agent 导出到：\n{dir_path}",
            )
        except Exception as e:
            logger.error("导出全部 YAML 失败: %s", e)
            QMessageBox.critical(self, "导出失败", f"导出出错：{e}")

    def _export_yaml(self, data: dict, default_name: str):
        """将单个 Agent 数据导出为 YAML 文件"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出 Agent YAML",
            str(_AGENTS_DIR / f"{default_name.lower()}.yaml"),
            "YAML 文件 (*.yaml *.yml)",
        )
        if not file_path:
            return

        try:
            export_data = self._prepare_export_data(data)
            with open(file_path, "w", encoding="utf-8") as f:
                yaml.dump(
                    export_data,
                    f,
                    allow_unicode=True,
                    default_flow_style=False,
                    sort_keys=False,
                )
            QMessageBox.information(self, "导出成功", f"已导出到：\n{file_path}")
        except Exception as e:
            logger.error("导出 YAML 失败: %s", e)
            QMessageBox.critical(self, "导出失败", f"导出出错：{e}")

    @staticmethod
    def _prepare_export_data(data: dict) -> dict:
        """准备导出数据（去除内部字段）"""
        export_keys = [
            "name",
            "role",
            "mission",
            "agent_type",
            "background",
            "personality",
            "expertise",
            "style",
            "strengths",
            "limits",
            "assigned_skills",
            "decision_priority",
            "quality_standards",
            "collaboration_rules",
            "enabled",
        ]
        return {k: data[k] for k in export_keys if k in data}

    # ------------------------------------------------------------------
    # 关闭
    # ------------------------------------------------------------------

    def _on_close(self):
        """关闭对话框，未保存时提示"""
        # 先保存当前编辑到内存
        self._save_current_to_memory()

        if self._dirty:
            reply = QMessageBox.question(
                self,
                "未保存的修改",
                "有未保存的修改。\n是否保存后再关闭？",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if reply == QMessageBox.StandardButton.Save:
                self._on_save()
                self.accept()
            elif reply == QMessageBox.StandardButton.Discard:
                self.reject()
            # Cancel: 不关闭
        else:
            self.accept()

    def closeEvent(self, event):
        """窗口关闭事件"""
        self._save_current_to_memory()
        if self._dirty:
            reply = QMessageBox.question(
                self,
                "未保存的修改",
                "有未保存的修改。\n是否保存后再关闭？",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if reply == QMessageBox.StandardButton.Save:
                self._on_save()
                event.accept()
            elif reply == QMessageBox.StandardButton.Discard:
                event.accept()
        else:
            event.accept()

    def _open_mcp_manager(self):
        from ui.admin.mcp_manager import MCPManagerDialog

        dialog = MCPManagerDialog(self)
        dialog.exec()

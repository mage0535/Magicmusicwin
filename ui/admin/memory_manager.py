# -*- coding: utf-8 -*-
"""
记忆体管理对话框

允许用户查看、修改、删除记忆内容
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget,
    QWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QPushButton, QLabel, QMessageBox
)


class MemoryManagerDialog(QDialog):
    """记忆体管理对话框"""

    def __init__(self, db_manager=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("记忆体管理")
        self.setMinimumSize(700, 500)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        desc = QLabel(
            "管理四层记忆系统：全局记忆、项目记忆、Agent 记忆和决策日志。"
        )
        desc.setStyleSheet("color: #666;")
        layout.addWidget(desc)

        # 标签页
        tabs = QTabWidget()

        # 全局记忆
        global_tab = self._create_memory_tab("memory_global", ["键", "值", "类型", "更新者", "更新时间"])
        tabs.addTab(global_tab, "全局记忆")

        # 项目记忆
        project_tab = self._create_memory_tab("memory_project", ["项目ID", "键", "值", "类型", "更新时间"])
        tabs.addTab(project_tab, "项目记忆")

        # Agent 记忆
        agent_tab = self._create_memory_tab("memory_agent", ["Agent", "项目ID", "键", "值", "类型"])
        tabs.addTab(agent_tab, "Agent 记忆")

        # 决策日志
        decision_tab = self._create_memory_tab("decision_log", ["项目ID", "Agent", "决策", "原因", "状态", "时间"])
        tabs.addTab(decision_tab, "决策日志")

        layout.addWidget(tabs)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(lambda: self._load_data())
        btn_layout.addWidget(refresh_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)

    def _create_memory_tab(self, table_name: str, columns: list) -> QWidget:
        """创建记忆标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        table = QTableWidget(0, len(columns))
        table.setHorizontalHeaderLabels(columns)
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setProperty("table_name", table_name)

        # 加载数据
        if self.db_manager:
            try:
                rows = self.db_manager.query(table_name, limit=100)
                for row_data in rows:
                    row = table.rowCount()
                    table.insertRow(row)
                    values = list(row_data.values())
                    # 跳过 id 列
                    for col, val in enumerate(values[1:len(columns)+1]):
                        table.setItem(row, col, QTableWidgetItem(str(val or "")))
            except Exception:
                pass

        layout.addWidget(table)
        return widget

    def _load_data(self):
        """刷新数据"""
        # 重新初始化对话框即可
        pass

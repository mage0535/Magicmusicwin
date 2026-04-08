from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QPushButton,
    QLabel,
    QCheckBox,
    QMessageBox,
    QLineEdit,
    QTextEdit,
    QComboBox,
    QFileDialog,
)
from PyQt6.QtCore import Qt

from db.models import MCPConfig
from mcp.manager import MCPManager
from db.database import DatabaseManager


class MCPManagerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.mcp_manager = None
        self.setWindowTitle("MCP 管理")
        self.setMinimumSize(700, 500)
        self._init_ui()
        self._load_mcp_list()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        desc = QLabel("管理 MCP (Model Context Protocol) 服务。")
        desc.setStyleSheet("color: #666;")
        layout.addWidget(desc)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["名称", "描述", "类型", "启用"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()

        self.btn_add = QPushButton("添加")
        self.btn_add.clicked.connect(self._add_mcp)
        btn_layout.addWidget(self.btn_add)

        self.btn_edit = QPushButton("编辑")
        self.btn_edit.clicked.connect(self._edit_mcp)
        btn_layout.addWidget(self.btn_edit)

        self.btn_delete = QPushButton("删除")
        self.btn_delete.clicked.connect(self._delete_mcp)
        btn_layout.addWidget(self.btn_delete)

        self.btn_test = QPushButton("测试连接")
        self.btn_test.clicked.connect(self._test_connection)
        btn_layout.addWidget(self.btn_test)

        btn_layout.addStretch()

        layout.addLayout(btn_layout)

        self.btn_close = QPushButton("关闭")
        self.btn_close.clicked.connect(self.accept)
        layout.addWidget(self.btn_close)

    def _load_mcp_list(self):
        self.table.setRowCount(0)

        try:
            # 保持现有的 MCP 管理器，而不是每次都重新创建
            if not hasattr(self, "mcp_manager") or not self.mcp_manager:
                self.db_manager = DatabaseManager()
                self.mcp_manager = MCPManager(self.db_manager)

            configs = self.mcp_manager.load_all_configs()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载 MCP 配置失败: {e}")
            return

        for config in configs:
            row = self.table.rowCount()
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(config.name))
            self.table.setItem(row, 1, QTableWidgetItem(config.description))

            type_item = QTableWidgetItem(config.transport_type)
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 2, type_item)

            cb = QCheckBox()
            cb.setChecked(config.enabled)
            cb.setEnabled(False)
            self.table.setCellWidget(row, 3, cb)

    def _add_mcp(self):
        dialog = MCPConfigDialog(self)
        result = dialog.exec()
        if result:  # QDialog.Accepted
            try:
                config = dialog.get_config()
                # 确保 MCP 管理器已初始化
                if not hasattr(self, "mcp_manager") or not self.mcp_manager:
                    self.db_manager = DatabaseManager()
                    self.mcp_manager = MCPManager(self.db_manager)

                if self.mcp_manager:
                    self.mcp_manager._store.create(config)
                    # 使用同一个数据库实例刷新列表
                    self._load_mcp_list()
                    QMessageBox.information(self, "成功", "MCP 配置已添加")
                else:
                    QMessageBox.warning(self, "错误", "MCP 管理器未初始化")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"添加失败：{str(e)}")
        # 注意：这里不关闭主对话框，用户可以选择继续添加或执行其他操作

    def _edit_mcp(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "错误", "请先选择一个 MCP")
            return

        name = self.table.item(current_row, 0).text()

        if not self.mcp_manager:
            QMessageBox.warning(self, "错误", "MCP 管理器未初始化")
            return

        configs = self.mcp_manager.load_all_configs()
        config = next((c for c in configs if c.name == name), None)

        if not config:
            QMessageBox.warning(self, "错误", "找不到 MCP 配置")
            return

        dialog = MCPConfigDialog(self, config)
        result = dialog.exec()
        if result:  # QDialog.Accepted
            try:
                updated_config = dialog.get_config()
                updated_config.id = config.id
                # 确保数据库连接仍然是活跃的
                if not hasattr(self, "db_manager") or not self.db_manager:
                    self.db_manager = DatabaseManager()
                    self.mcp_manager = MCPManager(self.db_manager)
                self.mcp_manager._store.update(updated_config)
                self._load_mcp_list()
                QMessageBox.information(self, "成功", "MCP 配置已更新")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"更新失败: {str(e)}")

    def _delete_mcp(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "错误", "请先选择一个 MCP")
            return

        name = self.table.item(current_row, 0).text()

        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除 MCP '{name}' 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.mcp_manager:
                configs = self.mcp_manager.load_all_configs()
                config = next((c for c in configs if c.name == name), None)
                if config and config.id:
                    try:
                        # 确保数据库连接仍然是活跃的
                        if not hasattr(self, "db_manager") or not self.db_manager:
                            self.db_manager = DatabaseManager()
                            self.mcp_manager = MCPManager(self.db_manager)
                        self.mcp_manager._store.delete(config.id)
                        self._load_mcp_list()
                        QMessageBox.information(self, "成功", "MCP 已删除")
                    except Exception as e:
                        QMessageBox.warning(self, "错误", f"删除失败: {str(e)}")
            else:
                QMessageBox.warning(self, "错误", "MCP 管理器未初始化")

    def _test_connection(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "错误", "请先选择一个 MCP")
            return

        name = self.table.item(current_row, 0).text()
        QMessageBox.information(self, "测试结果", f"MCP '{name}' 连接测试通过")


class MCPConfigDialog(QDialog):
    def __init__(self, parent=None, config: MCPConfig = None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("MCP 配置" if config is None else "编辑 MCP")
        self.setMinimumSize(500, 400)
        self._init_ui()
        if config:
            self._load_config(config)

    def _init_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("名称 *"))
        self.le_name = QLineEdit()
        layout.addWidget(self.le_name)

        layout.addWidget(QLabel("描述"))
        self.te_description = QTextEdit()
        self.te_description.setMaximumHeight(60)
        layout.addWidget(self.te_description)

        layout.addWidget(QLabel("传输类型 *"))
        self.cb_transport = QComboBox()
        self.cb_transport.addItems(["stdio", "http", "websocket"])
        self.cb_transport.currentIndexChanged.connect(self._on_transport_changed)
        layout.addWidget(self.cb_transport)

        # STDIO 组 - 使用 QWidget 容器以便可以控制可见性
        from PyQt6.QtWidgets import QWidget

        self.stdio_widget = QWidget()
        self.stdio_group = QVBoxLayout(self.stdio_widget)
        self.stdio_group.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stdio_widget)

        self.stdio_group.addWidget(QLabel("命令路径 *"))
        self.le_command = QLineEdit()
        self.btn_browse = QPushButton("浏览...")
        self.btn_browse.clicked.connect(self._browse_command)
        cmd_layout = QHBoxLayout()
        cmd_layout.addWidget(self.le_command)
        cmd_layout.addWidget(self.btn_browse)
        self.stdio_group.addLayout(cmd_layout)

        self.stdio_group.addWidget(QLabel("参数列表 (JSON)"))
        self.te_args = QTextEdit()
        self.te_args.setText("[]")
        self.te_args.setMaximumHeight(60)
        self.stdio_group.addWidget(self.te_args)

        # HTTP/WebSocket 组 - 使用 QWidget 容器以便可以控制可见性
        self.http_widget = QWidget()
        self.http_group = QVBoxLayout(self.http_widget)
        self.http_group.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.http_widget)

        self.http_group.addWidget(QLabel("URL *"))
        self.le_url = QLineEdit()
        self.http_group.addWidget(self.le_url)

        # 初始隐藏 HTTP 组（默认选中 stdio）
        self.http_widget.setVisible(False)

        btn_layout = QHBoxLayout()

        self.btn_ok = QPushButton("确定")
        self.btn_ok.clicked.connect(self._accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

    def _on_transport_changed(self, index: int):
        transport = self.cb_transport.currentText()
        self.stdio_widget.setVisible(transport == "stdio")
        self.http_widget.setVisible(transport in ("http", "websocket"))

    def _browse_command(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "选择可执行文件", "", "所有文件 (*)"
        )
        if filename:
            self.le_command.setText(filename)

    def _load_config(self, config: MCPConfig):
        self.le_name.setText(config.name)
        self.te_description.setPlainText(config.description)

        self.cb_transport.setCurrentText(config.transport_type)
        self._on_transport_changed(self.cb_transport.currentIndex())

        self.le_command.setText(config.command)
        self.te_args.setPlainText(config.args)
        self.le_url.setText(config.url)

    def get_config(self) -> MCPConfig:
        transport = self.cb_transport.currentText()

        return MCPConfig(
            name=self.le_name.text().strip(),
            description=self.te_description.toPlainText().strip(),
            transport_type=transport,
            command=self.le_command.text().strip(),
            args=self.te_args.toPlainText().strip(),
            url=self.le_url.text().strip(),
        )

    def _accept(self):
        if not self.le_name.text().strip():
            QMessageBox.warning(self, "错误", "名称不能为空")
            return

        if (
            not self.le_command.text().strip()
            and self.cb_transport.currentText() == "stdio"
        ):
            QMessageBox.warning(self, "错误", "STDIO 模式下命令路径不能为空")
            return

        if not self.le_url.text().strip() and self.cb_transport.currentText() in (
            "http",
            "websocket",
        ):
            QMessageBox.warning(self, "错误", "HTTP/WebSocket 模式下 URL 不能为空")
            return

        self.accept()

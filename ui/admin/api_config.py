# -*- coding: utf-8 -*-
"""
AI 服务商配置对话框

允许用户配置多个 AI 服务商的 API 信息，包括：
- 歌词文字生成（LLM）
- 简谱文字生成（LLM）
- 音乐文件生成（音乐 AI）

支持一键测试连接功能，验证配置是否正确。
"""

import asyncio
import json
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QComboBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QLabel,
    QCheckBox,
    QGroupBox,
    QWidget,
)
from PyQt6.QtCore import Qt, QThread, QObject, pyqtSignal, pyqtSlot


class TestWorker(QObject):
    """
    AI 服务商测试工作线程
    在后台线程中执行 API 测试请求，避免阻塞 UI
    """

    # 信号：测试完成，参数为 (success, message, source)
    # source: "form" 表示来自表单测试，"row_N" 表示来自表格第 N 行
    test_finished = pyqtSignal(bool, str, str)

    def run_test(self, api_key: str, api_url: str, model: str, source: str = "form"):
        """
        执行测试

        参数:
            api_key: API 密钥
            api_url: API 基础 URL
            model: 模型名称
            source: 测试来源标识
        """
        # 输入验证，防止注入攻击
        if not self._is_valid_api_input(api_key, api_url, model):
            self.test_finished.emit(False, "输入验证失败：非法字符或格式错误", source)
            return

        from ai.llm_client import LLMClient

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(
                LLMClient.test_connection(
                    api_key=api_key,
                    api_url=api_url,
                    model=model,
                )
            )
            self.test_finished.emit(result.success, result.message, source)
        except Exception as e:
            self.test_finished.emit(False, f"测试失败: {str(e)}", source)
        finally:
            loop.close()

    def _is_valid_api_input(self, api_key: str, api_url: str, model: str) -> bool:
        """
        验證 API 输入是否安全

        参数:
            api_key: API 密钥
            api_url: API 基础 URL
            model: 模型名称

        返回:
            是否为有效输入
        """
        import re
        from urllib.parse import urlparse

        # 验證 API Key - 基本格式檢查，避免特殊字符注入
        if (
            not isinstance(api_key, str) or len(api_key) > 2048
        ):  # 通常 API key 不會超過這個長度
            return False
        if any(
            char in api_key
            for char in ["<", ">", '"', "'", ";", "&", "|", "`", "$", "\\"]
        ):
            return False

        # 驗證 API URL - 確保是合法的 URL 格式
        if not isinstance(api_url, str) or len(api_url) > 2048:
            return False
        try:
            parsed = urlparse(api_url)
            if not all([parsed.scheme in ("http", "https"), parsed.netloc]):
                return False
            # 檢查是否有非法字符
            if any(
                char in api_url
                for char in ["<", ">", '"', "'", ";", "&", "|", "`", "$"]
            ):
                return False
        except Exception:
            return False

        # 驗證模型名稱 - 達到基本格式要求
        if not isinstance(model, str) or len(model) > 255:
            return False
        if any(
            char in model
            for char in ["<", ">", '"', "'", ";", "&", "|", "`", "$", "\\"]
        ):
            return False

        return True


class APIConfigDialog(QDialog):
    """AI 服务商配置对话框"""

    def __init__(self, db_manager=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("AI 服务配置")
        self.setMinimumSize(800, 550)
        self._init_ui()
        self._init_test_worker()
        self._load_providers()

    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)

        # 说明
        desc = QLabel(
            "配置 AI 服务商的 API 信息。支持 OpenAI 兼容接口的服务商。\n"
            "至少需要配置一个 LLM 服务用于歌词和简谱生成。"
            "添加后请点击「测试」验证配置是否正确。"
        )
        desc.setStyleSheet("color: #666; margin-bottom: 8px;")
        layout.addWidget(desc)

        # === 服务商列表表格（增加"操作"列） ===
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["服务商名称", "用途类型", "API URL", "模型", "API Key", "启用", "操作"]
        )
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table)

        # === 添加新服务商 ===
        add_group = QGroupBox("添加新服务商")
        add_layout = QFormLayout(add_group)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如：OpenAI、DeepSeek")
        add_layout.addRow("名称：", self.name_edit)

        self.type_combo = QComboBox()
        self.type_combo.addItems(
            [
                "llm (通用LLM)",
                "llm_lyrics (歌词LLM)",
                "llm_score (简谱LLM)",
                "music_gen (音乐生成)",
            ]
        )
        add_layout.addRow("用途：", self.type_combo)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://api.openai.com/v1")
        add_layout.addRow("API URL：", self.url_edit)

        self.model_edit = QLineEdit()
        self.model_edit.setPlaceholderText("例如：gpt-4o-mini, deepseek-chat")
        add_layout.addRow("模型：", self.model_edit)

        self.key_edit = QLineEdit()
        self.key_edit.setPlaceholderText("sk-...")
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        add_layout.addRow("API Key：", self.key_edit)

        layout.addWidget(add_group)

        # === 按钮 ===
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        # 测试表单中的配置
        self.test_form_btn = QPushButton("测试连接")
        self.test_form_btn.setStyleSheet(
            "QPushButton { background-color: #ff9800; color: white; "
            "border: none; border-radius: 4px; padding: 8px 16px; }"
            "QPushButton:hover { background-color: #f57c00; }"
            "QPushButton:disabled { background-color: #bdbdbd; }"
        )
        self.test_form_btn.clicked.connect(self._test_form_provider)
        btn_layout.addWidget(self.test_form_btn)

        add_btn = QPushButton("添加服务商")
        add_btn.setStyleSheet(
            "QPushButton { background-color: #4caf50; color: white; "
            "border: none; border-radius: 4px; padding: 8px 16px; }"
        )
        add_btn.clicked.connect(self._add_provider)
        btn_layout.addWidget(add_btn)

        del_btn = QPushButton("删除选中")
        del_btn.setStyleSheet(
            "QPushButton { background-color: #f44336; color: white; "
            "border: none; border-radius: 4px; padding: 8px 16px; }"
        )
        del_btn.clicked.connect(self._delete_selected)
        btn_layout.addWidget(del_btn)

        save_btn = QPushButton("保存并关闭")
        save_btn.setStyleSheet(
            "QPushButton { background-color: #1976d2; color: white; "
            "border: none; border-radius: 4px; padding: 8px 16px; }"
        )
        save_btn.clicked.connect(self._save_and_close)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _init_test_worker(self):
        """初始化测试工作线程"""
        self.test_thread = QThread()
        self.test_worker = TestWorker()
        self.test_worker.moveToThread(self.test_thread)
        self.test_worker.test_finished.connect(self._on_test_finished)
        self.test_thread.start()

    def _load_providers(self):
        """加载已有服务商配置"""
        if not self.db_manager:
            return

        try:
            providers = self.db_manager.get_api_providers(enabled_only=False)
            load_count = 0
            for p in providers:
                config = p.get("config", {})
                self._add_row(
                    name=p.get("name", ""),
                    ptype=p.get("provider_type", "llm"),
                    url=config.get("api_url", ""),
                    model=config.get("model", ""),
                    key=config.get("api_key", ""),
                    enabled=p.get("enabled", 1),
                )
                load_count += 1
            print(f"[DEBUG] 成功加载 {load_count} 个服务商配置")
        except Exception as e:
            print(f"[ERROR] 加载服务商配置失败：{e}")
            import traceback

            traceback.print_exc()

    def _add_row(self, name="", ptype="llm", url="", model="", key="", enabled=1):
        """添加一行到表格"""
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(name))
        self.table.setItem(row, 1, QTableWidgetItem(ptype))
        self.table.setItem(row, 2, QTableWidgetItem(url))
        self.table.setItem(row, 3, QTableWidgetItem(model))
        self.table.setItem(row, 4, QTableWidgetItem(key))

        # 启用复选框
        cb = QCheckBox()
        cb.setChecked(bool(enabled))
        self.table.setCellWidget(row, 5, cb)

        # 测试按钮
        test_btn = QPushButton("测试")
        test_btn.setStyleSheet(
            "QPushButton { background-color: #ff9800; color: white; "
            "border: none; border-radius: 3px; padding: 4px 10px; font-size: 12px; }"
            "QPushButton:hover { background-color: #f57c00; }"
            "QPushButton:disabled { background-color: #bdbdbd; }"
        )
        test_btn.clicked.connect(lambda checked, r=row: self._test_row_provider(r))
        self.table.setCellWidget(row, 6, test_btn)

    def _add_provider(self):
        """添加新服务商并立即保存到数据库"""
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入服务商名称")
            return

        if not self.db_manager:
            QMessageBox.warning(self, "错误", "数据库未初始化，无法保存")
            return

        ptype = self.type_combo.currentText().split(" ")[0]
        url = self.url_edit.text().strip()
        model = self.model_edit.text().strip()
        key = self.key_edit.text().strip()

        # 添加到表格
        self._add_row(name=name, ptype=ptype, url=url, model=model, key=key)

        # 立即保存到数据库
        try:
            self.db_manager.save_api_provider(
                {
                    "name": name,
                    "provider_type": ptype,
                    "config": {
                        "api_url": url,
                        "model": model,
                        "api_key": key,
                    },
                    "enabled": True,
                }
            )
            QMessageBox.information(self, "成功", f"服务商 '{name}' 已添加并保存！")
        except Exception as e:
            QMessageBox.warning(self, "保存失败", f"无法保存到数据库：{e}")
            # 回滚：删除刚添加的行
            self.table.removeRow(self.table.rowCount() - 1)
            return

        # 清空输入
        self.name_edit.clear()
        self.url_edit.clear()
        self.model_edit.clear()
        self.key_edit.clear()

    def _delete_selected(self):
        """删除选中行并从数据库删除"""
        if not self.db_manager:
            QMessageBox.warning(self, "错误", "数据库未初始化，无法删除")
            return

        rows = set(item.row() for item in self.table.selectedItems())
        if not rows:
            QMessageBox.warning(self, "提示", "请先选择要删除的服务商")
            return

        # 确认删除
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除选中的 {len(rows)} 个服务商吗？\n此操作不可恢复！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        # 从数据库和表格删除
        deleted_count = 0
        for row in sorted(rows, reverse=True):
            name_item = self.table.item(row, 0)
            if name_item:
                name = name_item.text()
                try:
                    # 从数据库删除
                    with self.db_manager.get_connection() as conn:
                        conn.execute(
                            "DELETE FROM api_providers WHERE name = ?", (name,)
                        )
                        conn.commit()
                    deleted_count += 1
                except Exception as e:
                    QMessageBox.warning(
                        self, "删除失败", f"无法从数据库删除 '{name}': {e}"
                    )
                    continue

            # 从表格删除
            self.table.removeRow(row)

        QMessageBox.information(self, "成功", f"已成功删除 {deleted_count} 个服务商")

    def _test_form_provider(self):
        """测试表单中填写的服务商配置"""
        api_url = self.url_edit.text().strip()
        api_key = self.key_edit.text().strip()
        model = self.model_edit.text().strip()

        if not api_url or not api_key or not model:
            QMessageBox.warning(self, "提示", "请先填写 API URL、模型名称和 API Key")
            return

        # 禁用按钮，显示测试中
        self.test_form_btn.setEnabled(False)
        self.test_form_btn.setText("测试中...")

        # 在后台线程执行测试
        self.test_worker.run_test(api_key, api_url, model, source="form")

    def _test_row_provider(self, row: int):
        """测试表格中指定行的服务商配置"""
        url = self.table.item(row, 2).text() if self.table.item(row, 2) else ""
        model = self.table.item(row, 3).text() if self.table.item(row, 3) else ""
        key = self.table.item(row, 4).text() if self.table.item(row, 4) else ""
        name = self.table.item(row, 0).text() if self.table.item(row, 0) else ""

        if not url or not key or not model:
            QMessageBox.warning(
                self, "提示", f"「{name}」的 API URL、模型或 API Key 为空，无法测试"
            )
            return

        # 禁用该行的测试按钮
        btn = self.table.cellWidget(row, 6)
        if btn:
            btn.setEnabled(False)
            btn.setText("测试中...")

        # 在后台线程执行测试
        self.test_worker.run_test(key, url, model, source=f"row_{row}")

    @pyqtSlot(bool, str, str)
    def _on_test_finished(self, success: bool, message: str, source: str):
        """
        测试完成回调

        参数:
            success: 是否成功
            message: 结果描述
            source: 测试来源（"form" 或 "row_N"）
        """
        if source == "form":
            # 恢复表单测试按钮
            self.test_form_btn.setEnabled(True)
            self.test_form_btn.setText("测试连接")
        elif source.startswith("row_"):
            # 恢复对应行的测试按钮
            try:
                row = int(source.split("_")[1])
                btn = self.table.cellWidget(row, 6)
                if btn:
                    btn.setEnabled(True)
                    btn.setText("测试")
            except (ValueError, IndexError):
                pass

        # 显示结果
        if success:
            QMessageBox.information(self, "测试成功", f"✅ {message}")
        else:
            QMessageBox.warning(self, "测试失败", f"❌ {message}")

    def _save_and_close(self):
        """关闭对话框（数据已即时保存）"""
        if not self.db_manager:
            QMessageBox.warning(
                self,
                "警告",
                "数据库未初始化！\n请重启应用程序。",
            )
            return

        QMessageBox.information(
            self,
            "提示",
            "所有更改已自动保存！\n配置将在下次启动时生效。",
        )
        self.accept()

    def closeEvent(self, event):
        """关闭时清理测试线程"""
        if self.test_thread.isRunning():
            self.test_thread.quit()
            self.test_thread.wait(3000)
        super().closeEvent(event)

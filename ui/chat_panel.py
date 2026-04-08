# -*- coding: utf-8 -*-
"""
MagicMusic 对话面板
用户与 AI Agent（主要是 Magic）进行多轮对话交互的核心界面
"""

import asyncio
import logging
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QLineEdit, QPushButton, QLabel, QScrollArea,
    QFrame, QComboBox, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, pyqtSlot, QObject, QTimer
from PyQt6.QtGui import QFont, QTextCursor, QColor

logger = logging.getLogger(__name__)


class ChatInputEdit(QTextEdit):
    """
    自定义输入框：Enter 发送，Shift+Enter 换行
    """
    send_requested = pyqtSignal()

    def keyPressEvent(self, event):
        if (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        ):
            self.send_requested.emit()
            return
        super().keyPressEvent(event)


class AIWorker(QObject):
    """
    AI 请求工作线程
    在后台线程中执行 AI 调用，避免阻塞 UI
    """
    # 信号：AI 响应完成
    response_ready = pyqtSignal(str, str)  # (agent_name, response_text)
    # 信号：流式响应更新
    stream_update = pyqtSignal(str)  # 文本片段
    # 信号：流式开始（携带 agent 名称）
    stream_started = pyqtSignal(str)  # agent_name
    # 信号：发生错误
    error_occurred = pyqtSignal(str)  # 错误信息
    # 信号：歌词已生成
    lyrics_ready = pyqtSignal(str)
    # 信号：简谱已生成
    score_ready = pyqtSignal(str)
    # 信号：状态更新（系统消息）
    status_update = pyqtSignal(str, str)  # (agent_name, status_text)
    # 信号：整个交互完成
    interaction_complete = pyqtSignal()

    def __init__(self, ai_router=None, orchestrator=None, db_manager=None):
        super().__init__()
        self.ai_router = ai_router
        self.orchestrator = orchestrator
        self.db_manager = db_manager
        self.project_id = None
        # 持久化 event loop，避免 httpx AsyncClient 绑定的 loop 被关闭
        self._loop = asyncio.new_event_loop()

    @pyqtSlot(str)
    def process_message(self, user_message: str):
        """
        处理用户消息，调用 AI 生成响应

        参数:
            user_message: 用户输入的消息文本
        """
        try:
            if self.ai_router and self.orchestrator:
                asyncio.set_event_loop(self._loop)
                self._loop.run_until_complete(
                    self._stream_process(user_message)
                )
            else:
                self.response_ready.emit(
                    "Magic",
                    "⚠️ AI 服务尚未配置。\n\n"
                    "请前往 [设置 → AI 服务配置] 添加至少一个 LLM 服务商的 API 配置。\n\n"
                    "配置完成后，我就可以开始帮你创作音乐了！"
                )
                self.interaction_complete.emit()
        except Exception as e:
            logger.error("AI 处理出错: %s", e)
            self.error_occurred.emit(f"AI 处理出错：{str(e)}")
            self.interaction_complete.emit()

    async def _stream_process(self, user_message: str):
        """内部异步方法：流式处理 AI 响应（支持多阶段 Agent 协作）"""
        current_agent = "Magic"
        started = False
        try:
            async for chunk in self.orchestrator.stream_process_user_input(
                user_message, self.project_id
            ):
                # 状态提示 → 显示为系统消息
                if "status" in chunk:
                    self.status_update.emit(
                        chunk.get("agent", "系统"), chunk["status"]
                    )
                    continue

                # 流式文本片段
                if "delta" in chunk:
                    chunk_agent = chunk.get("agent", current_agent)
                    if not started or chunk_agent != current_agent:
                        # 新的 Agent 开始输出，创建新的流式气泡
                        current_agent = chunk_agent
                        self.stream_started.emit(current_agent)
                        started = True
                    self.stream_update.emit(chunk["delta"])

                # Agent 完整响应（一个阶段结束）
                if "response" in chunk:
                    current_agent = chunk.get("agent", current_agent)
                    self.response_ready.emit(
                        current_agent, chunk["response"]
                    )
                    started = False  # 重置，为下一阶段做准备

                    if chunk.get("lyrics"):
                        self.lyrics_ready.emit(chunk["lyrics"])
                    if chunk.get("score"):
                        self.score_ready.emit(chunk["score"])

            # 所有阶段完成
            self.interaction_complete.emit()
        except Exception as e:
            logger.error("流式处理失败，回退到非流式: %s", e)
            try:
                result = await self.orchestrator.process_user_input(
                    user_message, self.project_id
                )
                current_agent = result.get("agent", "Magic")
                self.response_ready.emit(
                    current_agent, result.get("response", "")
                )
                if result.get("lyrics"):
                    self.lyrics_ready.emit(result["lyrics"])
                if result.get("score"):
                    self.score_ready.emit(result["score"])
            except Exception as e2:
                self.error_occurred.emit(f"AI 处理出错：{str(e2)}")
            self.interaction_complete.emit()

    def cleanup(self):
        """关闭持久化 event loop"""
        if self._loop and not self._loop.is_closed():
            self._loop.close()


class MessageBubble(QFrame):
    """
    消息气泡组件
    显示单条对话消息，区分用户消息和 AI 消息
    """

    def __init__(self, sender: str, message: str, is_user: bool = False,
                 timestamp: str = None, parent=None):
        super().__init__(parent)

        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setObjectName("messageBubble")

        # 根据发送者设置不同的样式
        if is_user:
            bg_color = "#e3f2fd"
            name_color = "#1565c0"
        else:
            agent_colors = {
                "Magic": ("#fff3e0", "#e65100"),
                "Word":  ("#f3e5f5", "#7b1fa2"),
                "Kiki":  ("#e8f5e9", "#2e7d32"),
                "Cat":   ("#fce4ec", "#c62828"),
            }
            colors = agent_colors.get(sender, ("#f5f5f5", "#424242"))
            bg_color = colors[0]
            name_color = colors[1]

        self.setStyleSheet(f"""
            QFrame#messageBubble {{
                background-color: {bg_color};
                border: 1px solid #e0e0e0;
                border-radius: 12px;
                padding: 8px 12px;
                margin: 4px 8px;
            }}
        """)

        # 布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)

        # 发送者名称和时间
        header_layout = QHBoxLayout()
        name_label = QLabel(sender)
        name_label.setStyleSheet(
            f"color: {name_color}; font-weight: bold; font-size: 12px;"
        )
        header_layout.addWidget(name_label)

        if timestamp:
            time_label = QLabel(timestamp)
            time_label.setStyleSheet("color: #999; font-size: 10px;")
            header_layout.addWidget(time_label)

        header_layout.addStretch()
        layout.addLayout(header_layout)

        # 消息内容 — 保存引用用于流式更新
        self.content_label = QLabel(message)
        self.content_label.setWordWrap(True)
        self.content_label.setMinimumWidth(100)
        self.content_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.content_label.setStyleSheet("font-size: 13px; line-height: 1.5;")
        layout.addWidget(self.content_label)

        # 设置大小策略
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )


class ChatPanel(QWidget):
    """
    对话面板主组件
    包含消息显示区域、输入区域和快捷操作按钮
    """

    # 信号：歌词生成完成
    lyrics_generated = pyqtSignal(str)
    # 信号：简谱生成完成
    score_generated = pyqtSignal(str)
    # 内部信号：发送消息到 worker 线程
    _send_to_worker = pyqtSignal(str)

    def __init__(self, ai_router=None, orchestrator=None, db_manager=None,
                 parent=None):
        super().__init__(parent)

        self.ai_router = ai_router
        self.orchestrator = orchestrator
        self.db_manager = db_manager
        self.project_id = None

        # 流式状态
        self.typing_bubble = None
        self._streaming_text = ""

        # 滚动节流：避免流式输出时过于频繁地触发滚动
        self._scroll_pending = False
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setSingleShot(True)
        self._scroll_timer.setInterval(50)
        self._scroll_timer.timeout.connect(self._do_scroll)

        # 初始化 UI
        self._init_ui()
        self._init_worker()
        self._show_welcome()

    def _init_ui(self):
        """初始化对话面板界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # === 顶部：当前对话 Agent 指示 ===
        header = QWidget()
        header.setStyleSheet(
            "background-color: #fafafa; border-bottom: 1px solid #e0e0e0;"
        )
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 8, 12, 8)

        self.agent_indicator = QLabel("🎵 正在与 Magic（音乐总监）对话")
        self.agent_indicator.setStyleSheet(
            "font-size: 13px; font-weight: bold; color: #e65100;"
        )
        header_layout.addWidget(self.agent_indicator)
        header_layout.addStretch()

        # 清空对话按钮
        clear_btn = QPushButton("清空对话")
        clear_btn.setStyleSheet(
            "QPushButton { color: #999; border: none; font-size: 12px; }"
            "QPushButton:hover { color: #e74c3c; }"
        )
        clear_btn.clicked.connect(self._clear_chat)
        header_layout.addWidget(clear_btn)

        layout.addWidget(header)

        # === 中间：消息显示区域 ===
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll_area.setStyleSheet(
            "QScrollArea { border: none; background-color: white; }"
        )

        # 消息容器
        self.messages_container = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setContentsMargins(0, 0, 0, 0)
        self.messages_layout.setSpacing(4)
        self.messages_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        scroll_area.setWidget(self.messages_container)
        self.scroll_area = scroll_area
        layout.addWidget(scroll_area, stretch=1)

        # 自动跟随底部：监听 scrollbar 变化
        self._auto_scroll = True
        self.scroll_area.verticalScrollBar().rangeChanged.connect(
            self._on_scrollbar_range_changed
        )
        self.scroll_area.verticalScrollBar().valueChanged.connect(
            self._on_scrollbar_value_changed
        )

        # === 底部：快捷操作区 ===
        quick_actions = QWidget()
        quick_actions.setStyleSheet(
            "background-color: #fafafa; border-top: 1px solid #e0e0e0;"
        )
        quick_layout = QHBoxLayout(quick_actions)
        quick_layout.setContentsMargins(12, 6, 12, 6)

        quick_buttons = [
            ("🎤 开始作词", "我想创作一首新歌"),
            ("🎵 开始作谱", "请帮我为这首歌写简谱"),
            ("🎸 开始编曲", "请帮我编曲"),
            ("📤 导出作品", "我想导出当前作品"),
        ]
        for text, command in quick_buttons:
            btn = QPushButton(text)
            btn.setStyleSheet(
                "QPushButton {"
                "  background-color: white; border: 1px solid #ddd;"
                "  border-radius: 16px; padding: 6px 14px;"
                "  font-size: 12px; color: #555;"
                "}"
                "QPushButton:hover {"
                "  background-color: #e3f2fd; border-color: #42a5f5;"
                "  color: #1565c0;"
                "}"
            )
            btn.clicked.connect(lambda checked, cmd=command: self._send_quick(cmd))
            quick_layout.addWidget(btn)

        quick_layout.addStretch()
        layout.addWidget(quick_actions)

        # === 底部：输入区域 ===
        input_area = QWidget()
        input_area.setStyleSheet("background-color: white;")
        input_layout = QHBoxLayout(input_area)
        input_layout.setContentsMargins(12, 8, 12, 8)

        # 文本输入框（Enter 发送，Shift+Enter 换行）
        self.input_edit = ChatInputEdit()
        self.input_edit.setPlaceholderText(
            "描述你的音乐灵感...（Enter 发送，Shift+Enter 换行）"
        )
        self.input_edit.setMaximumHeight(80)
        self.input_edit.setStyleSheet(
            "QTextEdit {"
            "  border: 1px solid #ddd; border-radius: 8px;"
            "  padding: 8px; font-size: 13px;"
            "}"
            "QTextEdit:focus { border-color: #42a5f5; }"
        )
        self.input_edit.send_requested.connect(self._on_send)
        input_layout.addWidget(self.input_edit)

        # 发送按钮
        self.send_btn = QPushButton("发送")
        self.send_btn.setFixedSize(80, 40)
        self.send_btn.setStyleSheet(
            "QPushButton {"
            "  background-color: #1976d2; color: white;"
            "  border: none; border-radius: 8px;"
            "  font-size: 14px; font-weight: bold;"
            "}"
            "QPushButton:hover { background-color: #1565c0; }"
            "QPushButton:pressed { background-color: #0d47a1; }"
            "QPushButton:disabled { background-color: #bdbdbd; }"
        )
        self.send_btn.clicked.connect(self._on_send)
        input_layout.addWidget(self.send_btn)

        layout.addWidget(input_area)

    def _init_worker(self):
        """初始化 AI 工作线程"""
        self.worker_thread = QThread()
        self.ai_worker = AIWorker(
            ai_router=self.ai_router,
            orchestrator=self.orchestrator,
            db_manager=self.db_manager
        )
        self.ai_worker.moveToThread(self.worker_thread)

        # 连接信号
        self._send_to_worker.connect(self.ai_worker.process_message)
        self.ai_worker.response_ready.connect(self._on_ai_response)
        self.ai_worker.error_occurred.connect(self._on_ai_error)
        self.ai_worker.stream_started.connect(self._on_stream_started)
        self.ai_worker.stream_update.connect(self._on_stream_chunk)
        self.ai_worker.status_update.connect(self._on_status_update)
        self.ai_worker.interaction_complete.connect(
            self._on_interaction_complete
        )
        self.ai_worker.lyrics_ready.connect(self.lyrics_generated)
        self.ai_worker.score_ready.connect(self.score_generated)
        self.worker_thread.finished.connect(self.ai_worker.cleanup)

        self.worker_thread.start()

    def _show_welcome(self):
        """显示欢迎消息"""
        welcome_msg = (
            "你好！我是 Magic，你的音乐总监 🎵\n\n"
            "我可以帮你完成以下工作：\n"
            "• 作词 - 描述你的灵感，我会帮你创作歌词\n"
            "• 作谱 - 为歌词谱写旋律简谱\n"
            "• 编曲 - 设计完整的编曲方案\n\n"
            "只需描述你的想法，比如：\n"
            "「我想写一首关于夏天海边的民谣，温暖治愈的感觉」\n\n"
            "准备好了就开始吧！"
        )
        self._add_message("Magic", welcome_msg, is_user=False)

    def _add_message(self, sender: str, message: str, is_user: bool = False):
        """添加一条消息到对话区域"""
        timestamp = datetime.now().strftime("%H:%M")

        bubble = MessageBubble(
            sender=sender,
            message=message,
            is_user=is_user,
            timestamp=timestamp
        )

        self.messages_layout.addWidget(bubble)

        # 滚动到底部
        self._scroll_to_bottom()

        # 保存到数据库
        if self.db_manager and self.project_id:
            try:
                self.db_manager.add_chat_message(
                    project_id=self.project_id,
                    sender=sender,
                    message=message,
                    is_user=is_user
                )
            except Exception as e:
                logger.debug("对话保存失败: %s", e)

    def _scroll_to_bottom(self):
        """请求滚动到底部（带节流，避免高频调用）"""
        self._auto_scroll = True
        if not self._scroll_timer.isActive():
            self._scroll_timer.start()

    def _scroll_to_bottom_now(self):
        """立即强制滚动到底部（用于关键时刻如消息完成）"""
        self._auto_scroll = True
        self._scroll_timer.stop()
        self._do_scroll()

    def _do_scroll(self):
        """执行滚动到底部（两阶段：先触发布局更新，再滚动）"""
        self._auto_scroll = True
        QTimer.singleShot(0, self._do_scroll_final)

    def _do_scroll_final(self):
        """布局更新完成后，执行实际滚动"""
        vbar = self.scroll_area.verticalScrollBar()
        vbar.setValue(vbar.maximum())

    def _on_scrollbar_range_changed(self, _min_val: int, max_val: int):
        """scrollbar range 变化时，如果处于自动跟随状态则滚到底部"""
        if self._auto_scroll:
            self.scroll_area.verticalScrollBar().setValue(max_val)

    def _on_scrollbar_value_changed(self, value: int):
        """检测用户是否手动滚动离开底部"""
        vbar = self.scroll_area.verticalScrollBar()
        self._auto_scroll = value >= vbar.maximum() - 30

    def _on_send(self):
        """发送按钮 / Enter 键处理"""
        if not self.send_btn.isEnabled():
            return

        message = self.input_edit.toPlainText().strip()
        if not message:
            return

        # 显示用户消息
        self._add_message("你", message, is_user=True)

        # 清空输入框
        self.input_edit.clear()

        # 禁用发送按钮，显示加载状态
        self.send_btn.setEnabled(False)
        self.send_btn.setText("思考中...")

        # 添加流式输出气泡（空内容，等待流式填充）
        self._add_streaming_bubble()

        # 通过信号发送到 worker 线程（确保在 worker 线程执行）
        self.ai_worker.project_id = self.project_id
        self._send_to_worker.emit(message)

    def _send_quick(self, command: str):
        """发送快捷命令"""
        self.input_edit.setPlainText(command)
        self._on_send()

    def _add_streaming_bubble(self, agent_name: str = "Magic"):
        """添加流式输出气泡"""
        self.typing_bubble = MessageBubble(
            sender=agent_name,
            message="正在思考...",
            is_user=False,
        )
        self.typing_bubble.setObjectName("typingIndicator")
        self._streaming_text = ""

        self.messages_layout.addWidget(self.typing_bubble)
        self._scroll_to_bottom()

    def _remove_streaming_bubble(self):
        """移除流式输出气泡"""
        if self.typing_bubble:
            self.typing_bubble.setParent(None)
            self.typing_bubble.deleteLater()
            self.typing_bubble = None
            self._streaming_text = ""

    @pyqtSlot(str)
    def _on_stream_started(self, agent_name: str):
        """
        新的流式阶段开始

        如果已有 typing bubble（可能是初始的或上一阶段遗留的），
        先移除旧的，再用正确的 Agent 创建新的。
        """
        agent_titles = {
            "Magic": "🎵 Magic（音乐总监）正在回复...",
            "Word": "✍️ Word（作词人）正在创作...",
            "Kiki": "🎸 Kiki（作谱人）正在编写...",
            "Cat": "🎹 Cat（编曲人）正在制作...",
        }
        self.agent_indicator.setText(
            agent_titles.get(agent_name, f"🎵 {agent_name} 正在回复...")
        )

        # 移除旧的 typing bubble，用正确的 Agent 重新创建
        if self.typing_bubble:
            self.typing_bubble.setParent(None)
            self.typing_bubble.deleteLater()
            self.typing_bubble = None

        self._add_streaming_bubble(agent_name)
        # 清空"正在思考..."，准备接收实际内容
        self.typing_bubble.content_label.setText("")
        self._streaming_text = ""

    @pyqtSlot(str)
    def _on_stream_chunk(self, text_chunk: str):
        """收到流式文本片段，追加到当前气泡"""
        if self.typing_bubble:
            self._streaming_text += text_chunk
            self.typing_bubble.content_label.setText(self._streaming_text)
            # 通知布局系统 label 尺寸已变化，需重新计算
            self.typing_bubble.content_label.updateGeometry()
            self.messages_layout.invalidate()
            self._scroll_to_bottom()  # 节流版本，不会过于频繁

    @pyqtSlot(str, str)
    def _on_ai_response(self, agent_name: str, response: str):
        """一个 Agent 阶段的响应完成（不一定是整个交互结束）"""
        self._remove_streaming_bubble()
        self._add_message(agent_name, response, is_user=False)
        self._scroll_to_bottom_now()
        # 注意：不在这里恢复发送按钮，由 _on_interaction_complete 负责

    @pyqtSlot(str, str)
    def _on_status_update(self, agent_name: str, status_text: str):
        """显示系统状态消息（灰色提示条）"""
        status_label = QLabel(status_text)
        status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_label.setWordWrap(True)
        status_label.setStyleSheet(
            "color: #888; font-size: 12px; padding: 6px 12px;"
            "margin: 2px 40px; background-color: #f5f5f5;"
            "border-radius: 10px;"
        )

        self.messages_layout.addWidget(status_label)
        self._scroll_to_bottom()

    @pyqtSlot()
    def _on_interaction_complete(self):
        """整个多阶段交互完成，恢复发送按钮"""
        # 清理可能残留的 typing bubble
        self._remove_streaming_bubble()

        self.send_btn.setEnabled(True)
        self.send_btn.setText("发送")

        # 恢复 Agent 指示器到空闲状态
        self.agent_indicator.setText("🎵 正在与 Magic（音乐总监）对话")

        # 确保最终滚动到底部
        self._scroll_to_bottom_now()

    @pyqtSlot(str)
    def _on_ai_error(self, error_msg: str):
        """AI 处理出错"""
        self._remove_streaming_bubble()
        self._add_message("系统", f"❌ {error_msg}", is_user=False)
        # interaction_complete 会在 worker 中 emit，这里只做 UI 清理

    def _clear_chat(self):
        """清空对话记录"""
        while self.messages_layout.count() > 0:
            item = self.messages_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self._show_welcome()

    def load_project(self, project_id: str):
        """加载项目的对话记录"""
        self.project_id = project_id
        self.ai_worker.project_id = project_id

        self._clear_chat()

        if self.db_manager:
            try:
                messages = self.db_manager.get_chat_history(project_id)
                for msg in messages:
                    self._add_message(
                        sender=msg["sender"],
                        message=msg["message"],
                        is_user=msg["is_user"]
                    )
            except Exception as e:
                logger.debug("对话历史加载失败: %s", e)

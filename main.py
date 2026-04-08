# -*- coding: utf-8 -*-
"""
MagicMusic - AI 智能音乐创作桌面应用

应用入口文件。
启动流程：
1. 初始化日志系统
2. 检测 FFmpeg 可用性
3. 初始化数据库
4. 加载 AI 服务配置
5. 初始化 Agent 调度器
6. 启动 PyQt6 主窗口
"""

import logging
import os
import sys
from pathlib import Path

# 确保项目根目录在 Python 路径中
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def setup_logging():
    """
    初始化日志系统

    日志级别：
    - 控制台：INFO
    - 文件：DEBUG（记录到 data/magicmusic.log）
    """
    log_dir = PROJECT_ROOT / "data"
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            # 控制台输出
            logging.StreamHandler(sys.stdout),
            # 文件输出
            logging.FileHandler(
                str(log_dir / "magicmusic.log"),
                encoding="utf-8",
            ),
        ],
    )
    # 降低第三方库的日志级别
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def check_dependencies():
    """
    启动时检查依赖项（仅检查必要项）

    FFmpeg 不在启动时检查，而是在编曲/音频导出操作时按需检测。

    返回:
        警告信息列表
    """
    warnings = []
    # FFmpeg 已改为按需检测，不在启动时检查
    return warnings


def main():
    """应用主入口"""
    # 1. 初始化日志
    setup_logging()
    logger = logging.getLogger("MagicMusic")
    logger.info("=" * 50)
    logger.info("MagicMusic v1.0.0 启动中...")
    logger.info("=" * 50)

    # 2. 检查依赖
    dep_warnings = check_dependencies()
    for w in dep_warnings:
        logger.warning(w)

    # 3. 初始化数据库
    logger.info("初始化数据库...")
    from db.database import DatabaseManager

    db_manager = DatabaseManager()
    logger.info("数据库初始化完成")

    # 4. 加载 AI 服务路由
    logger.info("加载 AI 服务配置...")
    from ai.ai_router import AIRouter

    ai_router = AIRouter(db_manager=db_manager)

    if ai_router.is_configured():
        status = ai_router.get_status()
        logger.info("AI 服务已加载: %s", status)
    else:
        logger.warning("AI 服务未配置，部分功能不可用")

    # 5. 初始化 Skill 注册表
    logger.info("初始化 Skill 系统...")
    from skills.skill_registry import SkillRegistry

    skill_registry = SkillRegistry()

    # 注册默认 Skills
    from skills.search_web import SearchWebSkill
    from skills.read_url import ReadUrlSkill
    from skills.compare_sources import CompareSourcesSkill
    from skills.extract_keywords import ExtractKeywordsSkill
    from skills.read_pdf import ReadPdfSkill
    from skills.read_docx import ReadDocxSkill
    from skills.build_lyric_prompt import BuildLyricPromptSkill
    from skills.build_melody_prompt import BuildMelodyPromptSkill

    skill_registry.register(SearchWebSkill())
    skill_registry.register(ReadUrlSkill())
    skill_registry.register(CompareSourcesSkill())
    skill_registry.register(ExtractKeywordsSkill())
    skill_registry.register(ReadPdfSkill())
    skill_registry.register(ReadDocxSkill())
    skill_registry.register(BuildLyricPromptSkill())
    skill_registry.register(BuildMelodyPromptSkill())
    logger.info(
        "Skill 系统初始化完成，已注册 %d 个 Skill", len(skill_registry.list_all())
    )

    # 6. 初始化 Agent 调度器
    logger.info("初始化 Agent 团队...")
    from agents.orchestrator import Orchestrator

    orchestrator = Orchestrator(
        ai_router=ai_router,
        db_manager=db_manager,
        skill_registry=skill_registry,
    )
    logger.info("Agent 团队初始化完成")

    # 7. 启动 PyQt6 界面
    logger.info("启动图形界面...")
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QFont, QIcon
    from ui.main_window import MainWindow

    app = QApplication(sys.argv)

    # 设置应用属性
    app.setApplicationName("MagicMusic")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("Magic&Kiki")

    # 设置应用图标（兼容 PyInstaller 打包路径）
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后，资源在 _MEIPASS 临时目录
        _base_path = Path(sys._MEIPASS)
    else:
        _base_path = PROJECT_ROOT
    _icon_path = _base_path / "logo.png"
    if _icon_path.exists():
        app.setWindowIcon(QIcon(str(_icon_path)))
        logger.info("应用图标已加载: %s", _icon_path)
    else:
        # 回退到 .ico
        _ico_path = _base_path / "logo.ico"
        if _ico_path.exists():
            app.setWindowIcon(QIcon(str(_ico_path)))
            logger.info("应用图标已加载: %s", _ico_path)

    # 设置全局字体
    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    # 设置应用样式表
    app.setStyleSheet("""
        QMainWindow {
            background-color: #ffffff;
        }
        QToolTip {
            background-color: #333;
            color: white;
            border: 1px solid #555;
            padding: 4px;
            border-radius: 4px;
        }
        QMenuBar {
            background-color: #fafafa;
            border-bottom: 1px solid #e0e0e0;
        }
        QMenuBar::item:selected {
            background-color: #e3f2fd;
        }
        QMenu {
            background-color: white;
            border: 1px solid #e0e0e0;
        }
        QMenu::item:selected {
            background-color: #e3f2fd;
        }
    """)

    # 创建主窗口
    window = MainWindow(
        db_manager=db_manager,
        ai_router=ai_router,
        orchestrator=orchestrator,
    )

    # 更新 AI 状态指示
    if ai_router.is_configured():
        window.update_ai_status(True, "已配置")
    else:
        window.update_ai_status(False)

    # 显示依赖警告
    if dep_warnings:
        from PyQt6.QtWidgets import QMessageBox

        QMessageBox.warning(window, "启动提示", "\n\n".join(dep_warnings))

    window.show()
    logger.info("MagicMusic 启动完成！")

    # 进入事件循环
    exit_code = app.exec()

    # 清理
    logger.info("MagicMusic 正在关闭...")
    db_manager.close()
    logger.info("MagicMusic 已关闭")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()

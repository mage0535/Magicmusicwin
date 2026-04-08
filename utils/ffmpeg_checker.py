# -*- coding: utf-8 -*-
"""
FFmpeg 检测与自动下载模块

功能：
- 启动时自动检测系统 PATH 中是否有 ffmpeg
- 未找到时提示用户并提供自动下载安装选项
- 下载后配置到应用内部路径
"""

import logging
import os
import platform
import shutil
import subprocess
import zipfile
from pathlib import Path
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# FFmpeg 下载地址（Windows 版本）
FFMPEG_DOWNLOAD_URL = (
    "https://github.com/BtbN/FFmpeg-Builds/releases/download/"
    "latest/ffmpeg-master-latest-win64-gpl.zip"
)

# 应用内部 FFmpeg 存放路径
FFMPEG_LOCAL_DIR = Path(__file__).resolve().parent.parent / "data" / "ffmpeg"


def check_ffmpeg() -> bool:
    """
    检测系统中是否安装了 FFmpeg

    返回:
        True 表示 ffmpeg 可用，False 表示不可用
    """
    # 先检查系统 PATH
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        logger.info("在系统 PATH 中找到 FFmpeg: %s", ffmpeg_path)
        return True

    # 再检查应用内部路径
    local_ffmpeg = FFMPEG_LOCAL_DIR / "ffmpeg.exe"
    if local_ffmpeg.exists():
        logger.info("在应用内部找到 FFmpeg: %s", local_ffmpeg)
        # 添加到 PATH
        os.environ["PATH"] = str(FFMPEG_LOCAL_DIR) + os.pathsep + os.environ.get("PATH", "")
        return True

    logger.warning("未找到 FFmpeg")
    return False


def get_ffmpeg_path() -> Optional[str]:
    """
    获取 FFmpeg 可执行文件路径

    返回:
        FFmpeg 路径字符串，未找到返回 None
    """
    # 系统 PATH 中的 ffmpeg
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    # 应用内部路径
    local_ffmpeg = FFMPEG_LOCAL_DIR / "ffmpeg.exe"
    if local_ffmpeg.exists():
        return str(local_ffmpeg)

    return None


def download_ffmpeg(progress_callback=None) -> str:
    """
    下载并安装 FFmpeg 到应用内部目录

    参数:
        progress_callback: 进度回调函数，接收 (已下载字节数, 总字节数)

    返回:
        FFmpeg 可执行文件路径

    异常:
        RuntimeError: 下载或解压失败
    """
    logger.info("开始下载 FFmpeg...")

    # 确保目录存在
    FFMPEG_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = FFMPEG_LOCAL_DIR / "ffmpeg.zip"

    try:
        # 下载 FFmpeg 压缩包
        response = requests.get(FFMPEG_DOWNLOAD_URL, stream=True, timeout=300)
        response.raise_for_status()

        total_size = int(response.headers.get("content-length", 0))
        downloaded = 0

        with open(zip_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
                if progress_callback:
                    progress_callback(downloaded, total_size)

        logger.info("FFmpeg 下载完成，开始解压...")

        # 解压
        with zipfile.ZipFile(zip_path, "r") as zf:
            # 找到 bin 目录下的 ffmpeg.exe
            for name in zf.namelist():
                if name.endswith("bin/ffmpeg.exe"):
                    # 提取到本地目录
                    data = zf.read(name)
                    ffmpeg_exe = FFMPEG_LOCAL_DIR / "ffmpeg.exe"
                    ffmpeg_exe.write_bytes(data)
                    logger.info("FFmpeg 已解压到: %s", ffmpeg_exe)
                elif name.endswith("bin/ffprobe.exe"):
                    data = zf.read(name)
                    ffprobe_exe = FFMPEG_LOCAL_DIR / "ffprobe.exe"
                    ffprobe_exe.write_bytes(data)

        # 清理压缩包
        zip_path.unlink(missing_ok=True)

        # 添加到 PATH
        os.environ["PATH"] = str(FFMPEG_LOCAL_DIR) + os.pathsep + os.environ.get("PATH", "")

        ffmpeg_path = str(FFMPEG_LOCAL_DIR / "ffmpeg.exe")
        logger.info("FFmpeg 安装完成: %s", ffmpeg_path)
        return ffmpeg_path

    except Exception as e:
        # 清理失败的下载
        zip_path.unlink(missing_ok=True)
        raise RuntimeError(f"FFmpeg 下载失败: {e}") from e

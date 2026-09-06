"""
VideoResize 工具函数模块 / Utility Helpers Module

提供时间格式化、文件大小格式化、路径处理等通用工具函数。
Provides general-purpose utility functions for time formatting, file size
formatting, path handling, and more.
"""

import math
import os
import shutil
import sys
from typing import List, Optional, Tuple

from core.presets import SUPPORTED_INPUT_EXTENSIONS


# ---------------------------------------------------------------------------
# 时间格式化 / Time Formatting
# ---------------------------------------------------------------------------

def format_time(seconds: float) -> str:
    """
    将秒数转换为 HH:MM:SS 格式字符串。
    Convert seconds to HH:MM:SS format string.

    Args:
        seconds: 总秒数（非负）/ Total seconds (non-negative).

    Returns:
        格式化的时间字符串 / Formatted time string, e.g. "01:23:45".

    Examples:
        >>> format_time(0)
        '00:00:00'
        >>> format_time(3661.5)
        '01:01:02'
    """
    if seconds < 0:
        seconds = 0.0

    total_secs = int(math.floor(seconds))
    hours = total_secs // 3600
    minutes = (total_secs % 3600) // 60
    secs = total_secs % 60

    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def normalize_time_str(time_str: str) -> str:
    """
    将用户输入的各种时间格式规整化为标准的 HH:MM:SS 或 HH:MM:SS.ms 格式。
    支持输入示例：
      - "14", "14s", "14秒" -> "00:00:14"
      - "01:30" (分:秒) -> "00:01:30"
      - "00:00:14" (时:分:秒) -> "00:00:14"
      - 中文全角冒号 "00：00：14" -> "00:00:14"
    """
    time_str = time_str.strip()
    if not time_str:
        return ""
    
    # 替换中文全角冒号及常见后缀
    cleaned = (
        time_str.replace("：", ":")
        .replace("秒", "")
        .replace("s", "")
        .replace("S", "")
        .strip()
    )
    
    parts = cleaned.split(":")
    try:
        if len(parts) == 1:
            total_sec = float(parts[0])
        elif len(parts) == 2:
            total_sec = int(parts[0]) * 60.0 + float(parts[1])
        elif len(parts) == 3:
            total_sec = int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
        else:
            raise ValueError(f"时间格式无效 / Invalid time format: '{time_str}'")
    except ValueError as e:
        raise ValueError(f"无法解析时间数值 / Failed to parse time: '{time_str}'") from e

    if total_sec < 0:
        raise ValueError(f"时间不能为负数 / Time cannot be negative: '{time_str}'")

    hours = int(total_sec // 3600)
    minutes = int((total_sec % 3600) // 60)
    seconds = total_sec % 60
    if seconds.is_integer():
        return f"{hours:02d}:{minutes:02d}:{int(seconds):02d}"
    else:
        return f"{hours:02d}:{minutes:02d}:{seconds:06.3f}"


def parse_time(time_str: str) -> float:
    """
    将时间字符串转换为总秒数。支持 HH:MM:SS, MM:SS, 纯数字秒数及全角冒号。
    Convert a time string to total seconds. Supports HH:MM:SS, MM:SS, raw seconds, and full-width colons.
    """
    time_str = time_str.strip()
    if not time_str:
        raise ValueError("时间字符串为空 / Time string is empty")

    # 替换中文全角冒号及常见后缀
    cleaned = (
        time_str.replace("：", ":")
        .replace("秒", "")
        .replace("s", "")
        .replace("S", "")
        .strip()
    )

    parts = cleaned.split(":")
    try:
        if len(parts) == 1:
            total_sec = float(parts[0])
        elif len(parts) == 2:
            total_sec = int(parts[0]) * 60.0 + float(parts[1])
        elif len(parts) == 3:
            total_sec = int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
        else:
            raise ValueError(
                f"时间格式无效，请输入如 00:00:14 或 14 / Invalid time format: '{time_str}'"
            )
    except ValueError as e:
        raise ValueError(
            f"时间数值解析失败 / Failed to parse time values: '{time_str}'"
        ) from e

    if total_sec < 0:
        raise ValueError(f"时间不能为负数 / Time values cannot be negative: '{time_str}'")

    return total_sec


# ---------------------------------------------------------------------------
# 文件大小格式化 / File Size Formatting
# ---------------------------------------------------------------------------

def format_file_size(size_bytes: int) -> str:
    """
    将字节数转换为人类可读的文件大小字符串。
    Convert bytes to a human-readable file size string.

    Args:
        size_bytes: 文件大小（字节）/ File size in bytes.

    Returns:
        格式化的文件大小字符串 / Formatted file size string.

    Examples:
        >>> format_file_size(0)
        '0 B'
        >>> format_file_size(1536)
        '1.50 KB'
        >>> format_file_size(1073741824)
        '1.00 GB'
    """
    if size_bytes < 0:
        size_bytes = 0

    if size_bytes == 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB"]
    unit_index = 0

    size = float(size_bytes)
    while size >= 1024.0 and unit_index < len(units) - 1:
        size /= 1024.0
        unit_index += 1

    if unit_index == 0:
        return f"{int(size)} B"
    return f"{size:.2f} {units[unit_index]}"


# ---------------------------------------------------------------------------
# 视频文件扫描 / Video File Scanning
# ---------------------------------------------------------------------------

def get_video_files(directory: str) -> List[str]:
    """
    扫描目录中的视频文件（非递归）。
    Scan a directory for video files (non-recursive).

    使用 SUPPORTED_INPUT_EXTENSIONS 中定义的扩展名列表进行过滤。
    Uses the extension list defined in SUPPORTED_INPUT_EXTENSIONS for filtering.

    Args:
        directory: 要扫描的目录路径 / Directory path to scan.

    Returns:
        视频文件的完整路径列表（按文件名排序）。
        Sorted list of full paths to video files.
    """
    if not os.path.isdir(directory):
        return []

    video_files: List[str] = []
    supported = {ext.lower() for ext in SUPPORTED_INPUT_EXTENSIONS}

    try:
        for entry in os.scandir(directory):
            if entry.is_file():
                _, ext = os.path.splitext(entry.name)
                if ext.lower() in supported:
                    video_files.append(entry.path)
    except PermissionError:
        pass

    video_files.sort(key=lambda p: os.path.basename(p).lower())
    return video_files


# ---------------------------------------------------------------------------
# 唯一文件名 / Unique Filename
# ---------------------------------------------------------------------------

def ensure_unique_filename(filepath: str) -> str:
    """
    确保文件路径唯一，若文件已存在则追加序号。
    Ensure a file path is unique; appends a numeric suffix if it already exists.

    Args:
        filepath: 原始文件路径 / Original file path.

    Returns:
        唯一的文件路径 / A unique file path.

    Examples:
        如果 "output.mp4" 已存在，返回 "output (1).mp4"。
        If "output.mp4" exists, returns "output (1).mp4".
        如果 "output (1).mp4" 也存在，返回 "output (2).mp4"，以此类推。
        If "output (1).mp4" also exists, returns "output (2).mp4", and so on.
    """
    if not os.path.exists(filepath):
        return filepath

    directory = os.path.dirname(filepath)
    basename = os.path.basename(filepath)
    name, ext = os.path.splitext(basename)

    counter = 1
    while True:
        new_name = f"{name} ({counter}){ext}"
        new_path = os.path.join(directory, new_name)
        if not os.path.exists(new_path):
            return new_path
        counter += 1


# ---------------------------------------------------------------------------
# FFmpeg 路径查找 / FFmpeg Path Detection
# ---------------------------------------------------------------------------

def get_ffmpeg_path() -> Tuple[Optional[str], Optional[str]]:
    """
    查找 ffmpeg 和 ffprobe 的可执行文件路径。
    Locate ffmpeg and ffprobe executables.

    检测顺序 / Detection order:
        1. 项目根目录下的 ./ffmpeg/ 子目录 / ./ffmpeg/ subdirectory under project root
        2. 脚本所在目录 / Script directory
        3. 系统 PATH / System PATH

    Returns:
        (ffmpeg_path, ffprobe_path) 元组。找不到时对应值为 None。
        Tuple of (ffmpeg_path, ffprobe_path). Values are None if not found.
    """
    exe_suffix = ".exe" if sys.platform == "win32" else ""
    ffmpeg_name = f"ffmpeg{exe_suffix}"
    ffprobe_name = f"ffprobe{exe_suffix}"

    # --- 1) PyInstaller sys.frozen or Project root ./ffmpeg/ subdirectory ---
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        base_dir = os.path.dirname(sys.executable)
    else:
        # Running as a script
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.dirname(script_dir)
        
    ffmpeg_subdir = os.path.join(base_dir, "ffmpeg")

    ffmpeg_candidate = os.path.join(ffmpeg_subdir, ffmpeg_name)
    ffprobe_candidate = os.path.join(ffmpeg_subdir, ffprobe_name)
    if os.path.isfile(ffmpeg_candidate) and os.path.isfile(ffprobe_candidate):
        return ffmpeg_candidate, ffprobe_candidate

    # --- 2) Try base_dir directly (just in case) ---
    ffmpeg_candidate = os.path.join(base_dir, ffmpeg_name)
    ffprobe_candidate = os.path.join(base_dir, ffprobe_name)
    if os.path.isfile(ffmpeg_candidate) and os.path.isfile(ffprobe_candidate):
        return ffmpeg_candidate, ffprobe_candidate

    # --- 3) 系统 PATH / System PATH ---
    ffmpeg_in_path = shutil.which("ffmpeg")
    ffprobe_in_path = shutil.which("ffprobe")
    if ffmpeg_in_path and ffprobe_in_path:
        return ffmpeg_in_path, ffprobe_in_path

    # 部分找到也返回 / Return partial results if available
    return ffmpeg_in_path, ffprobe_in_path

"""
VideoResize 预设配置模块 / Presets Configuration Module

定义视频处理相关的所有预设参数，包括格式、编解码器、分辨率、帧率等。
Defines all preset parameters for video processing, including formats, codecs,
resolutions, frame rates, and more.
"""

from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# 视频输出格式 / Video Output Formats
# 映射显示名称到文件扩展名
# Maps display names to file extensions
# ---------------------------------------------------------------------------
VIDEO_FORMATS: Dict[str, str] = {
    "MP4":  ".mp4",
    "AVI":  ".avi",
    "MKV":  ".mkv",
    "MOV":  ".mov",
    "WebM": ".webm",
    "FLV":  ".flv",
    "WMV":  ".wmv",
    "TS":   ".ts",
}

# ---------------------------------------------------------------------------
# 视频编解码器 / Video Codecs
# 映射显示名称到 ffmpeg 编解码器名称
# Maps display names to ffmpeg codec names
# ---------------------------------------------------------------------------
VIDEO_CODECS: Dict[str, str] = {
    "H.264":      "libx264",
    "H.265/HEVC": "libx265",
    "VP9":        "libvpx-vp9",
    "Copy":       "copy",
}

# ---------------------------------------------------------------------------
# 音频编解码器 / Audio Codecs
# 映射显示名称到 ffmpeg 编解码器名称
# Maps display names to ffmpeg codec names
# ---------------------------------------------------------------------------
AUDIO_CODECS: Dict[str, str] = {
    "AAC":  "aac",
    "MP3":  "libmp3lame",
    "Opus": "libopus",
    "Copy": "copy",
}

# ---------------------------------------------------------------------------
# 音轨处理模式 / Audio Track Modes
# 映射显示名称到内部处理标识符
# Maps display names to internal identifiers for track handling
# ---------------------------------------------------------------------------
AUDIO_TRACK_MODES: Dict[str, str] = {
    "保留所有音轨 (Keep All)": "all",
    "删除所有音轨 (Remove All)": "none",
    "仅保留第一条 (Keep First)": "first",
}

# ---------------------------------------------------------------------------
# 等分切割时长 / Split Durations
# 映射显示名称到时长（秒）
# Maps display names to duration in seconds
# ---------------------------------------------------------------------------
SPLIT_DURATIONS: Dict[str, int] = {
    "5分钟 (5 mins)": 300,
    "10分钟 (10 mins)": 600,
    "15分钟 (15 mins)": 900,
    "30分钟 (30 mins)": 1800,
}


# ---------------------------------------------------------------------------
# 分辨率预设 / Resolution Presets
# 映射显示名称到 (宽, 高) 元组，None 表示保持原始分辨率
# Maps display names to (width, height) tuples; None = keep original
# ---------------------------------------------------------------------------
RESOLUTIONS: Dict[str, Optional[Tuple[int, int]]] = {
    "原始 (Original)":    None,
    "1920x1080 (1080p)": (1920, 1080),
    "1280x720 (720p)":   (1280, 720),
    "854x480 (480p)":    (854, 480),
    "640x360 (360p)":    (640, 360),
}

# ---------------------------------------------------------------------------
# 帧率预设 / Frame Rate Presets
# 映射显示名称到帧率数值，None 表示保持原始帧率
# Maps display names to frame rate values; None = keep original
# ---------------------------------------------------------------------------
FRAME_RATES: Dict[str, Optional[int]] = {
    "原始 (Original)": None,
    "60fps":          60,
    "30fps":          30,
    "24fps":          24,
    "15fps":          15,
}

# ---------------------------------------------------------------------------
# CRF (恒定质量因子) 范围 / Constant Rate Factor Range
# 值越小质量越高，文件越大；值越大质量越低，文件越小
# Lower = higher quality & larger file; Higher = lower quality & smaller file
# ---------------------------------------------------------------------------
CRF_RANGE: Dict[str, int] = {
    "min":     0,
    "max":     51,
    "default": 23,
}

# ---------------------------------------------------------------------------
# 支持的输入格式 / Supported Input Extensions
# 可作为输入打开的视频文件扩展名列表
# List of video file extensions that can be opened as input
# ---------------------------------------------------------------------------
SUPPORTED_INPUT_EXTENSIONS: List[str] = [
    ".mp4", ".avi", ".mkv", ".mov", ".webm", ".flv", ".wmv",
    ".ts", ".m4v", ".mpg", ".mpeg", ".3gp", ".vob", ".ogv",
    ".m2ts", ".mts", ".divx", ".f4v", ".rm", ".rmvb",
]

# ---------------------------------------------------------------------------
# 默认输出格式 / Default Output Format
# ---------------------------------------------------------------------------
DEFAULT_OUTPUT_FORMAT: str = "mp4"

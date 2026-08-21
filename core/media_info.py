"""
VideoResize 媒体信息模块 / Media Info Module

使用 ffprobe 获取视频文件的详细信息，包括时长、分辨率、编解码器等。
Uses ffprobe to retrieve detailed video file information including duration,
resolution, codecs, and more.
"""

import json
import logging
import os
import subprocess
import sys
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class MediaInfo:
    """
    媒体信息查询类 / Media Information Query Class

    封装 ffprobe 调用，提供视频文件元数据的结构化访问。
    Wraps ffprobe calls to provide structured access to video file metadata.
    """

    def __init__(self, ffprobe_path: str) -> None:
        """
        初始化 MediaInfo 实例。
        Initialize a MediaInfo instance.

        Args:
            ffprobe_path: ffprobe 可执行文件的路径 / Path to the ffprobe executable.
        """
        self.ffprobe_path: str = ffprobe_path

    def _get_startupinfo(self) -> Optional[subprocess.STARTUPINFO]:
        """
        获取 Windows 下隐藏控制台窗口的 STARTUPINFO。
        Get STARTUPINFO to hide the console window on Windows.

        Returns:
            STARTUPINFO 对象（仅 Windows），其他平台返回 None。
            A STARTUPINFO object (Windows only); None on other platforms.
        """
        if sys.platform == "win32":
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = subprocess.SW_HIDE
            return si
        return None

    def _run_ffprobe(self, args: list) -> Optional[Dict[str, Any]]:
        """
        执行 ffprobe 命令并返回解析后的 JSON 输出。
        Execute an ffprobe command and return the parsed JSON output.

        Args:
            args: ffprobe 命令行参数列表 / List of ffprobe command-line arguments.

        Returns:
            解析后的 JSON 字典，失败时返回 None。
            Parsed JSON dict on success, None on failure.
        """
        cmd = [self.ffprobe_path] + args
        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                startupinfo=self._get_startupinfo(),
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                timeout=30,
            )
            if result.returncode != 0:
                logger.error(
                    "ffprobe 返回非零退出码 / ffprobe returned non-zero exit code: %d\n%s",
                    result.returncode,
                    result.stderr.decode("utf-8", errors="replace"),
                )
                return None
            return json.loads(result.stdout.decode("utf-8", errors="replace"))
        except FileNotFoundError:
            logger.error("找不到 ffprobe / ffprobe not found at: %s", self.ffprobe_path)
            return None
        except subprocess.TimeoutExpired:
            logger.error("ffprobe 执行超时 / ffprobe timed out")
            return None
        except json.JSONDecodeError as e:
            logger.error("ffprobe JSON 解析失败 / Failed to parse ffprobe JSON: %s", e)
            return None
        except Exception as e:
            logger.error("ffprobe 执行异常 / ffprobe execution error: %s", e)
            return None

    @staticmethod
    def _safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
        """安全转换为 float / Safely convert a value to float."""
        if value is None:
            return default
        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def _safe_int(value: Any, default: Optional[int] = None) -> Optional[int]:
        """安全转换为 int / Safely convert a value to int."""
        if value is None:
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            return default

    def _parse_fps(self, stream: Dict[str, Any]) -> Optional[float]:
        """
        从流信息中解析帧率。
        Parse frame rate from stream information.

        尝试依次从 r_frame_rate 和 avg_frame_rate 中获取。
        Tries r_frame_rate first, then avg_frame_rate.

        Args:
            stream: ffprobe 视频流字典 / ffprobe video stream dict.

        Returns:
            帧率（float），解析失败返回 None。
            Frame rate as float, or None if parsing fails.
        """
        for key in ("r_frame_rate", "avg_frame_rate"):
            raw = stream.get(key)
            if not raw or raw == "0/0":
                continue
            try:
                if "/" in raw:
                    num, den = raw.split("/")
                    den_f = float(den)
                    if den_f != 0:
                        return round(float(num) / den_f, 2)
                else:
                    return float(raw)
            except (ValueError, ZeroDivisionError):
                continue
        return None

    def get_info(self, filepath: str) -> Optional[Dict[str, Any]]:
        """
        获取视频文件的完整信息。
        Get complete information about a video file.

        Args:
            filepath: 视频文件路径 / Path to the video file.

        Returns:
            包含以下键的字典 / Dict with the following keys:
                - duration (float | None): 时长（秒）/ Duration in seconds
                - width (int | None): 视频宽度 / Video width
                - height (int | None): 视频高度 / Video height
                - codec_name (str | None): 视频编解码器 / Video codec name
                - bit_rate (int | None): 视频比特率 / Video bitrate (bps)
                - fps (float | None): 帧率 / Frame rate
                - audio_codec (str | None): 音频编解码器 / Audio codec name
                - audio_bitrate (int | None): 音频比特率 / Audio bitrate (bps)
                - file_size (int | None): 文件大小（字节）/ File size in bytes
            失败时返回 None / None on failure.
        """
        if not os.path.isfile(filepath):
            logger.error("文件不存在 / File not found: %s", filepath)
            return None

        data = self._run_ffprobe([
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            filepath,
        ])

        if data is None:
            return None

        # --- 初始化结果 / Initialize result ---
        info: Dict[str, Any] = {
            "duration": None,
            "width": None,
            "height": None,
            "codec_name": None,
            "bit_rate": None,
            "fps": None,
            "audio_codec": None,
            "audio_bitrate": None,
            "file_size": None,
            "audio_streams": [],
        }

        # --- 格式级信息 / Format-level info ---
        fmt = data.get("format", {})
        info["duration"] = self._safe_float(fmt.get("duration"))
        info["bit_rate"] = self._safe_int(fmt.get("bit_rate"))

        # 文件大小：优先用 format.size，备用 os.path.getsize
        # File size: prefer format.size, fall back to os.path.getsize
        fmt_size = self._safe_int(fmt.get("size"))
        if fmt_size is not None:
            info["file_size"] = fmt_size
        else:
            try:
                info["file_size"] = os.path.getsize(filepath)
            except OSError:
                info["file_size"] = None

        # --- 流级信息 / Stream-level info ---
        streams = data.get("streams", [])
        audio_index = 0

        for stream in streams:
            codec_type = stream.get("codec_type", "")

            if codec_type == "video" and info["codec_name"] is None:
                info["codec_name"] = stream.get("codec_name")
                info["width"] = self._safe_int(stream.get("width"))
                info["height"] = self._safe_int(stream.get("height"))
                info["fps"] = self._parse_fps(stream)
                # 流级比特率覆盖格式级 / Stream-level bitrate overrides format-level
                stream_bitrate = self._safe_int(stream.get("bit_rate"))
                if stream_bitrate is not None:
                    info["bit_rate"] = stream_bitrate

            elif codec_type == "audio":
                # Only set the main audio codec/bitrate from the first audio track
                if info["audio_codec"] is None:
                    info["audio_codec"] = stream.get("codec_name")
                    info["audio_bitrate"] = self._safe_int(stream.get("bit_rate"))
                
                # Extract track metadata
                tags = stream.get("tags", {})
                lang = tags.get("language", "und")
                title = tags.get("title", "")
                
                track_info = {
                    "index": audio_index,
                    "codec": stream.get("codec_name", "unknown"),
                    "language": lang,
                    "title": title
                }
                info["audio_streams"].append(track_info)
                audio_index += 1

        return info

    def get_duration(self, filepath: str) -> Optional[float]:
        """
        快速查询视频文件时长。
        Quickly query the duration of a video file.

        仅请求格式信息以获取最快的响应速度。
        Requests only format info for the fastest response.

        Args:
            filepath: 视频文件路径 / Path to the video file.

        Returns:
            时长（秒），失败时返回 None。
            Duration in seconds, or None on failure.
        """
        if not os.path.isfile(filepath):
            logger.error("文件不存在 / File not found: %s", filepath)
            return None

        data = self._run_ffprobe([
            "-v", "quiet",
            "-print_format", "json",
            "-show_entries", "format=duration",
            filepath,
        ])

        if data is None:
            return None

        return self._safe_float(data.get("format", {}).get("duration"))

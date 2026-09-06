"""
VideoResize FFmpeg 引擎模块 / FFmpeg Engine Module

封装 FFmpeg 命令构建与执行，支持进度回调和取消操作。
Wraps FFmpeg command building and execution with progress callbacks
and cancellation support.
"""

import logging
import os
import glob
import shutil
import subprocess
import sys
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.media_info import MediaInfo

logger = logging.getLogger(__name__)


class FFmpegEngine:
    """
    FFmpeg 处理引擎 / FFmpeg Processing Engine

    负责构建和执行 ffmpeg 命令，实时解析进度，支持线程安全的取消操作。
    Builds and executes ffmpeg commands, parses real-time progress, and supports
    thread-safe cancellation.
    """

    def __init__(
        self,
        ffmpeg_path: Optional[str] = None,
        ffprobe_path: Optional[str] = None,
    ) -> None:
        """
        初始化 FFmpegEngine，自动检测 ffmpeg/ffprobe 路径。
        Initialize FFmpegEngine, auto-detecting ffmpeg/ffprobe paths.

        检测顺序 / Detection order:
            1. 脚本同目录下的 ./ffmpeg/ 子目录 / ./ffmpeg/ subdirectory relative to script
            2. 系统 PATH / System PATH

        Args:
            ffmpeg_path:  ffmpeg 可执行文件路径（可选，None 则自动检测）。
                          Path to ffmpeg executable (optional; auto-detected if None).
            ffprobe_path: ffprobe 可执行文件路径（可选，None 则自动检测）。
                          Path to ffprobe executable (optional; auto-detected if None).
        """
        if ffmpeg_path and ffprobe_path:
            self.ffmpeg_path: str = ffmpeg_path
            self.ffprobe_path: str = ffprobe_path
        else:
            detected_ffmpeg, detected_ffprobe = self._auto_detect()
            self.ffmpeg_path = ffmpeg_path or detected_ffmpeg
            self.ffprobe_path = ffprobe_path or detected_ffprobe

        self._media_info = MediaInfo(self.ffprobe_path)
        logger.info("FFmpeg 路径 / FFmpeg path: %s", self.ffmpeg_path)
        logger.info("FFprobe 路径 / FFprobe path: %s", self.ffprobe_path)

    # ------------------------------------------------------------------
    # 路径自动检测 / Path Auto-Detection
    # ------------------------------------------------------------------

    @staticmethod
    def _auto_detect() -> Tuple[str, str]:
        """
        自动检测 ffmpeg 和 ffprobe 的路径。
        Auto-detect ffmpeg and ffprobe paths.

        Returns:
            (ffmpeg_path, ffprobe_path) 元组 / Tuple of paths.
        """
        exe_suffix = ".exe" if sys.platform == "win32" else ""

        # 1) 检查脚本同级 ./ffmpeg/ 子目录 / Check ./ffmpeg/ subdirectory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)  # 上一级即项目根目录
        ffmpeg_subdir = os.path.join(project_root, "ffmpeg")

        ffmpeg_candidate = os.path.join(ffmpeg_subdir, f"ffmpeg{exe_suffix}")
        ffprobe_candidate = os.path.join(ffmpeg_subdir, f"ffprobe{exe_suffix}")

        if os.path.isfile(ffmpeg_candidate) and os.path.isfile(ffprobe_candidate):
            logger.info("在 ./ffmpeg/ 子目录找到 / Found in ./ffmpeg/ subdirectory")
            return ffmpeg_candidate, ffprobe_candidate

        # 2) 检查系统 PATH / Check system PATH
        ffmpeg_in_path = shutil.which("ffmpeg")
        ffprobe_in_path = shutil.which("ffprobe")

        if ffmpeg_in_path and ffprobe_in_path:
            logger.info("在系统 PATH 找到 / Found in system PATH")
            return ffmpeg_in_path, ffprobe_in_path

        # 回退：返回纯名称，运行时可能报错
        # Fallback: return bare names; may fail at runtime
        logger.warning(
            "未找到 ffmpeg/ffprobe，使用默认名称 / "
            "ffmpeg/ffprobe not found, using bare names"
        )
        return f"ffmpeg{exe_suffix}", f"ffprobe{exe_suffix}"

    # ------------------------------------------------------------------
    # 平台工具 / Platform Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _get_startupinfo() -> Optional[subprocess.STARTUPINFO]:
        """
        获取 Windows 下隐藏控制台窗口的 STARTUPINFO。
        Get STARTUPINFO to hide the console window on Windows.
        """
        if sys.platform == "win32":
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = subprocess.SW_HIDE
            return si
        return None

    @staticmethod
    def _get_creationflags() -> int:
        """获取 Windows 进程创建标志 / Get Windows process creation flags."""
        if sys.platform == "win32":
            return subprocess.CREATE_NO_WINDOW
        return 0

    # ------------------------------------------------------------------
    # 命令构建 / Command Building
    # ------------------------------------------------------------------

    def build_command(
        self,
        input_path: str,
        output_path: str,
        settings: Dict[str, Any],
    ) -> List[str]:
        """
        根据设置构建 ffmpeg 命令行参数列表。
        Build the ffmpeg command-line argument list from settings.

        Args:
            input_path:  输入文件路径 / Input file path.
            output_path: 输出文件路径 / Output file path.
            settings: 转码设置字典 / Transcoding settings dict containing:
                - video_codec (str): ffmpeg 视频编解码器名称 / ffmpeg video codec name
                - audio_codec (str): ffmpeg 音频编解码器名称 / ffmpeg audio codec name
                - crf (int | None): 恒定质量因子 / Constant Rate Factor
                - resolution (tuple[int, int] | None): 目标分辨率 / Target resolution
                - framerate (int | None): 目标帧率 / Target frame rate
                - start_time (str | None): 起始时间 (HH:MM:SS) / Start time
                - end_time (str | None): 结束时间 (HH:MM:SS) / End time

        Returns:
            完整的 ffmpeg 命令参数列表 / Complete ffmpeg command argument list.
        """
        cmd: List[str] = [self.ffmpeg_path, "-y", "-loglevel", "warning"]

        # --- 时间裁剪（输入前选项，提高 seek 效率）/ Trim (input-side for fast seek) ---
        start_time: Optional[str] = settings.get("start_time")
        end_time: Optional[str] = settings.get("end_time")

        if start_time:
            cmd.extend(["-ss", start_time])
        if end_time:
            cmd.extend(["-to", end_time])

        # --- 输入 / Input ---
        cmd.extend(["-i", input_path])

        # --- 视频编解码器 / Video codec ---
        video_codec: str = settings.get("video_codec", "libx264")
        cmd.extend(["-c:v", video_codec])

        # --- CRF（仅对非 copy 编解码器有效）/ CRF (only for non-copy codecs) ---
        if video_codec != "copy":
            crf = settings.get("crf")
            if crf is not None:
                cmd.extend(["-crf", str(int(crf))])

        # --- 分辨率 / Resolution ---
        resolution = settings.get("resolution")
        if resolution is not None and video_codec != "copy":
            width, height = resolution
            # 使用 scale 滤镜，确保尺寸为偶数 / Use scale filter, ensure even dimensions
            cmd.extend([
                "-vf",
                f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
            ])

        # --- 帧率 / Frame rate ---
        framerate = settings.get("framerate")
        if framerate is not None and video_codec != "copy":
            cmd.extend(["-r", str(int(framerate))])

        # --- 音轨处理与编码 / Audio track mapping & codec ---
        audio_track: str = settings.get("audio_track", "all")
        if audio_track == "删除所有音轨 (Remove All)" or audio_track == "none":
            cmd.extend(["-an"])
        elif audio_track == "保留所有音轨 (Keep All)" or audio_track == "all":
            # 映射第一条视频流和所有音频流 / Map first video and all audio streams
            cmd.extend(["-map", "0:v:0?", "-map", "0:a?"])
            audio_codec: str = settings.get("audio_codec", "aac")
            cmd.extend(["-c:a", audio_codec])
        elif audio_track == "仅保留第一条 (Keep First)" or audio_track == "first":
            # ffmpeg default behavior (best video, best audio)
            audio_codec: str = settings.get("audio_codec", "aac")
            cmd.extend(["-c:a", audio_codec])
        elif audio_track.startswith("[Track "):
            # Dynamic track: "[Track 1] aac (eng)"
            try:
                track_idx = int(audio_track.split("]")[0].split(" ")[1])
                cmd.extend(["-map", "0:v:0?", "-map", f"0:a:{track_idx}?"])
            except (IndexError, ValueError):
                # Fallback to keep all if parsing fails
                cmd.extend(["-map", "0:v:0?", "-map", "0:a?"])
            
            audio_codec: str = settings.get("audio_codec", "aac")
            cmd.extend(["-c:a", audio_codec])
        else:
            # Fallback for old modes
            if audio_track == "none":
                cmd.extend(["-an"])
            else:
                if audio_track == "all":
                    cmd.extend(["-map", "0:v:0?", "-map", "0:a?"])
                audio_codec: str = settings.get("audio_codec", "aac")
                cmd.extend(["-c:a", audio_codec])

        # --- 进度输出 / Progress output ---
        cmd.extend(["-progress", "pipe:1", "-nostats"])

        # --- 分割模式 / Split Mode ---
        if settings.get("process_mode") == "等分切割 (Split)":
            duration = settings.get("split_duration", 300)
            cmd.extend(["-f", "segment", "-segment_time", str(duration), "-reset_timestamps", "1"])

        # --- 输出 / Output ---
        cmd.append(output_path)

        return cmd

    # ------------------------------------------------------------------
    # 执行 / Execution
    # ------------------------------------------------------------------

    def run(
        self,
        input_path: str,
        output_path: str,
        settings: Dict[str, Any],
        progress_callback: Optional[Callable[[float], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> bool:
        """
        执行 ffmpeg 转码任务。
        Execute an ffmpeg transcoding task.

        Args:
            input_path:        输入文件路径 / Input file path.
            output_path:       输出文件路径 / Output file path.
            settings:          转码设置（见 build_command）/ Transcoding settings.
            progress_callback: 进度回调函数，接收百分比 (0.0‒100.0)。
                               Progress callback receiving percentage (0.0–100.0).
            cancel_event:      取消事件，设置后终止处理。
                               Cancel event; when set, terminates processing.

        Returns:
            True 表示成功，False 表示失败或取消。
            True on success, False on failure or cancellation.
        """
        # 获取总时长用于计算进度及按份数切割 / Get total duration for progress and splitting
        total_duration_s: Optional[float] = self._media_info.get_duration(input_path)
        expected_duration_s: Optional[float] = total_duration_s

        if settings.get("process_mode") == "截取片段 (Trim)" or settings.get("trim_enabled"):
            try:
                from utils.helpers import parse_time
                s_val = settings.get("start_time")
                e_val = settings.get("end_time")
                s_sec = parse_time(str(s_val)) if s_val else 0.0
                if e_val:
                    e_sec = parse_time(str(e_val))
                    expected_duration_s = max(e_sec - s_sec, 0.1)
                elif total_duration_s:
                    expected_duration_s = max(total_duration_s - s_sec, 0.1)
            except Exception:
                pass

        # 修改输出路径以支持分段 / Modify output path for segmenting
        if settings.get("process_mode") == "等分切割 (Split)":
            base, ext = os.path.splitext(output_path)
            output_path = f"{base}_%03d{ext}"
            
            if settings.get("split_method") == "parts":
                parts = settings.get("split_parts", 2)
                if total_duration_s and total_duration_s > 0:
                    settings["split_duration"] = int(total_duration_s / parts)
                else:
                    settings["split_duration"] = 300  # Fallback

        cmd = self.build_command(input_path, output_path, settings)
        logger.info("执行命令 / Executing command: %s", " ".join(cmd))

        process: Optional[subprocess.Popen] = None
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                startupinfo=self._get_startupinfo(),
                creationflags=self._get_creationflags(),
            )

            # --- 逐行读取 stdout 解析进度 / Read stdout line-by-line for progress ---
            assert process.stdout is not None
            from collections import deque
            last_output: deque[str] = deque(maxlen=50)
            for raw_line in process.stdout:
                # 检查取消 / Check cancellation
                if cancel_event is not None and cancel_event.is_set():
                    logger.info("用户取消 / User cancelled")
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    # 清理未完成的输出文件 / Clean up incomplete output file
                    self._cleanup_file(output_path)
                    return False

                line = raw_line.decode("utf-8", errors="replace").strip()
                if line and not line.startswith(("frame=", "fps=", "stream_", "bitrate=")):
                    last_output.append(line)

                # 解析 out_time_ms 用于进度 / Parse out_time_ms for progress
                if (
                    line.startswith("out_time_ms=")
                    and progress_callback is not None
                    and expected_duration_s is not None
                    and expected_duration_s > 0
                ):
                    try:
                        out_time_us = int(line.split("=", 1)[1])
                        out_time_s = out_time_us / 1_000_000.0
                        percentage = min((out_time_s / expected_duration_s) * 100.0, 100.0)
                        progress_callback(percentage)
                    except (ValueError, IndexError):
                        pass

            # 等待进程结束 / Wait for process to finish
            process.wait()

            if process.returncode == 0:
                logger.info("转码完成 / Transcoding completed successfully")
                if progress_callback is not None:
                    progress_callback(100.0)
                return True
            else:
                stderr_output = "\n".join(last_output)
                logger.error(
                    "ffmpeg 退出码 / ffmpeg exit code: %d\n%s",
                    process.returncode,
                    stderr_output,
                )
                return False

        except FileNotFoundError:
            logger.error("找不到 ffmpeg / ffmpeg not found at: %s", self.ffmpeg_path)
            return False
        except Exception as e:
            logger.error("ffmpeg 执行异常 / ffmpeg execution error: %s", e)
            if process is not None and process.poll() is None:
                process.kill()
            return False

    # ------------------------------------------------------------------
    # 媒体信息 / Media Info
    # ------------------------------------------------------------------

    def get_media_info(self, filepath: str) -> Optional[Dict[str, Any]]:
        """
        获取媒体文件信息（委托给 MediaInfo）。
        Get media file information (delegates to MediaInfo).

        Args:
            filepath: 文件路径 / File path.

        Returns:
            媒体信息字典，失败返回 None / Media info dict, or None on failure.
        """
        return self._media_info.get_info(filepath)

    # ------------------------------------------------------------------
    # 内部工具 / Internal Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _cleanup_file(filepath: str) -> None:
        """
        安全删除文件 / Safely delete a file.

        Args:
            filepath: 要删除的文件路径 / Path to file to delete.
        """
        try:
            if "%03d" in filepath:
                # Cleanup segments using glob
                pattern = filepath.replace("%03d", "*")
                for f in glob.glob(pattern):
                    if os.path.isfile(f):
                        os.remove(f)
                        logger.info("已清理分段文件 / Cleaned up segment: %s", f)
            else:
                if os.path.isfile(filepath):
                    os.remove(filepath)
                    logger.info("已清理文件 / Cleaned up file: %s", filepath)
        except OSError as e:
            logger.error("清理文件失败 / Failed to clean up file %s: %s", filepath, e)

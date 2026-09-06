"""Single-file processing mode UI.

Provides file input/output selection, file-info display, settings,
progress tracking, and threaded FFmpeg execution for a single video file.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any

import customtkinter


from ui.progress_panel import ProgressPanel
from ui.settings_panel import SettingsPanel
from ui.theme import COLORS, FONTS, PADDING
from core.presets import VIDEO_FORMATS, VIDEO_CODECS, AUDIO_CODECS, AUDIO_TRACK_MODES, RESOLUTIONS, FRAME_RATES
from utils.helpers import parse_time, ensure_unique_filename

# Video file-type filter for the open dialog
_VIDEO_FILETYPES = [
    ("视频文件", "*.mp4 *.mkv *.avi *.mov *.wmv *.flv *.webm *.ts *.m4v *.mpg *.mpeg *.3gp"),
    ("所有文件", "*.*"),
]


class SingleModeFrame(customtkinter.CTkScrollableFrame):
    """Scrollable full-screen frame for processing a single video file."""

    def __init__(self, parent: Any, log_callback: Any = None, **kwargs: Any) -> None:
        # Remove log_callback from kwargs before passing to super
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._engine: Any | None = None
        self._processing = False
        self._cancel_event = threading.Event()
        self._worker_thread: threading.Thread | None = None
        self._log_cb = log_callback

        # Variables
        self._input_var = customtkinter.StringVar()
        self._output_var = customtkinter.StringVar()

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        pad_s = PADDING["section"]
        pad_w = PADDING["widget"]

        self.columnconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        row = 0

        # ===== File input / output section =====
        file_frame = customtkinter.CTkFrame(
            self, fg_color=COLORS["bg_dark"],
            corner_radius=12, border_width=1, border_color=COLORS["border"],
        )
        file_frame.grid(row=row, column=0, padx=pad_s, pady=(pad_s, pad_w), sticky="ew")
        file_frame.columnconfigure(1, weight=1)
        row += 1

        # Input file
        customtkinter.CTkLabel(
            file_frame, text="📂 输入文件:", font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).grid(row=0, column=0, padx=(pad_s, pad_w), pady=(pad_s, pad_w // 2), sticky="e")

        self._input_entry = customtkinter.CTkEntry(
            file_frame, textvariable=self._input_var,
            font=FONTS["body"], fg_color=COLORS["bg_medium"],
            border_color=COLORS["border"], text_color=COLORS["text_primary"],
        )
        self._input_entry.grid(
            row=0, column=1, padx=0, pady=(pad_s, pad_w // 2), sticky="ew",
        )

        customtkinter.CTkButton(
            file_frame, text="浏览", width=70, font=FONTS["body"],
            fg_color=COLORS["bg_light"], hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"], corner_radius=8,
            command=self.on_browse_input,
        ).grid(row=0, column=2, padx=(pad_w, pad_s), pady=(pad_s, pad_w // 2))

        # Output directory
        customtkinter.CTkLabel(
            file_frame, text="📁 输出目录:", font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).grid(row=1, column=0, padx=(pad_s, pad_w), pady=(pad_w // 2, pad_s), sticky="e")

        self._output_entry = customtkinter.CTkEntry(
            file_frame, textvariable=self._output_var,
            font=FONTS["body"], fg_color=COLORS["bg_medium"],
            border_color=COLORS["border"], text_color=COLORS["text_primary"],
        )
        self._output_entry.grid(
            row=1, column=1, padx=0, pady=(pad_w // 2, pad_s), sticky="ew",
        )

        customtkinter.CTkButton(
            file_frame, text="浏览", width=70, font=FONTS["body"],
            fg_color=COLORS["bg_light"], hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"], corner_radius=8,
            command=self.on_browse_output,
        ).grid(row=1, column=2, padx=(pad_w, pad_s), pady=(pad_w // 2, pad_s))

        # File info label (shown after selection)
        self._info_label = customtkinter.CTkLabel(
            file_frame, text="", font=FONTS["small"],
            text_color=COLORS["text_dim"], anchor="w", wraplength=600,
        )
        self._info_label.grid(
            row=2, column=0, columnspan=3,
            padx=pad_s, pady=(0, pad_w), sticky="w",
        )

        # ===== Action buttons =====
        btn_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=row, column=0, padx=pad_s, pady=pad_w, sticky="ew")
        btn_frame.columnconfigure(0, weight=1)
        row += 1

        self._start_btn = customtkinter.CTkButton(
            btn_frame, text="▶ 开始处理", font=FONTS["heading"],
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"], corner_radius=10,
            height=42, command=self.on_start,
        )
        self._start_btn.grid(row=0, column=0, padx=(0, pad_w), sticky="ew")

        self._cancel_btn = customtkinter.CTkButton(
            btn_frame, text="⏹ 取消", font=FONTS["heading"],
            fg_color=COLORS["error"], hover_color="#D32F2F",
            text_color=COLORS["text_primary"], corner_radius=10,
            height=42, state="disabled", command=self.on_cancel,
        )
        self._cancel_btn.grid(row=0, column=1, padx=(pad_w, 0), sticky="e")

        # ===== Settings panel =====
        self._settings = SettingsPanel(self)
        self._settings.grid(row=row, column=0, padx=pad_s, pady=pad_w, sticky="ew")
        row += 1

        # ===== Progress panel =====
        self._progress = ProgressPanel(self)
        self._progress.grid(row=row, column=0, padx=pad_s, pady=pad_w, sticky="ew")
        row += 1




    # ------------------------------------------------------------------
    # Browse dialogs
    # ------------------------------------------------------------------
    def on_browse_input(self) -> None:
        """Open file dialog to select an input video file."""
        path = filedialog.askopenfilename(
            title="选择视频文件",
            filetypes=_VIDEO_FILETYPES,
        )
        if path:
            self._input_var.set(path)
            
            # Fetch audio track info
            if getattr(self, "_engine", None) is not None:
                info = self._engine.get_media_info(path)
                if info:
                    audio_streams = info.get("audio_streams", [])
                    self._settings.update_audio_tracks(audio_streams)

            # Auto-generate output filename
            if not self._output_var.get():
                self._output_var.set(str(Path(path).parent))
            self._show_file_info(path)

    def on_browse_output(self) -> None:
        """Open directory dialog for the output folder."""
        path = filedialog.askdirectory(title="选择输出目录")
        if path:
            self._output_var.set(path)

    # ------------------------------------------------------------------
    # File info
    # ------------------------------------------------------------------
    def _show_file_info(self, filepath: str) -> None:
        """Attempt to display basic file information."""
        try:
            p = Path(filepath)
            size_mb = p.stat().st_size / (1024 * 1024)
            info_parts = [f"文件: {p.name}", f"大小: {size_mb:.1f} MB"]

            # Try engine's media_info for detailed info
            if self._engine is not None:
                try:
                    media = self._engine.get_media_info(filepath)
                    if media:
                        duration = media.get("duration", 0)
                        if duration:
                            mins, secs = divmod(int(duration), 60)
                            hrs, mins = divmod(mins, 60)
                            info_parts.append(f"时长: {hrs:02d}:{mins:02d}:{secs:02d}")
                        w = media.get("width")
                        h = media.get("height")
                        if w and h:
                            info_parts.append(f"分辨率: {w}×{h}")
                        codec = media.get("codec_name")
                        if codec:
                            info_parts.append(f"编码: {codec}")
                except Exception:
                    pass  # ffprobe not available; show basic info only

            self._info_label.configure(text="  |  ".join(info_parts))
        except Exception:
            self._info_label.configure(text="")

    # ------------------------------------------------------------------
    # Processing
    # ------------------------------------------------------------------
    def set_engine(self, engine: Any) -> None:
        """Set the FFmpegEngine instance to use for processing."""
        self._engine = engine

    def on_start(self) -> None:
        """Validate inputs and start processing in a background thread."""
        input_path = self._input_var.get().strip()
        output_dir = self._output_var.get().strip()

        # Validation
        if not input_path:
            messagebox.showwarning("输入错误", "请选择输入文件。")
            return
        if not os.path.isfile(input_path):
            messagebox.showwarning("输入错误", "输入文件不存在。")
            return
        if not output_dir:
            messagebox.showwarning("输入错误", "请选择输出目录。")
            return
        if not os.path.isdir(output_dir):
            try:
                os.makedirs(output_dir, exist_ok=True)
            except OSError:
                messagebox.showerror("错误", "无法创建输出目录。")
                return

        settings = self._settings.get_settings()

        # Validate trim times if enabled
        if settings.get("process_mode") == "截取片段 (Trim)":
            start_raw = settings.get("start_time", "").strip()
            end_raw = settings.get("end_time", "").strip()
            if not start_raw and not end_raw:
                messagebox.showwarning("输入提示", "请至少设置截取的开始时间或结束时间。")
                return
            try:
                start_sec = parse_time(start_raw) if start_raw else 0.0
            except Exception:
                messagebox.showwarning("格式错误", f"开始时间格式无法识别: '{start_raw}'\n请输入如 00:00:14 或纯数字秒数 14")
                return
            try:
                end_sec = parse_time(end_raw) if end_raw else None
            except Exception:
                messagebox.showwarning("格式错误", f"结束时间格式无法识别: '{end_raw}'\n请输入如 00:00:20 或纯数字秒数 20")
                return
            if end_sec is not None and end_sec <= start_sec:
                messagebox.showwarning(
                    "时间错误",
                    f"结束时间 ({end_raw}) 必须大于开始时间 ({start_raw or '00:00:00'})。\n\n如需截取前 14 秒，请将开始时间设为 00:00:00，结束时间设为 00:00:14。"
                )
                return

        if self._engine is None:
            messagebox.showerror("错误", "处理引擎未初始化。")
            return

        # Prepare UI
        self._processing = True
        self._cancel_event.clear()
        self._start_btn.configure(state="disabled")
        self._cancel_btn.configure(state="normal")
        self._progress.reset()
        self._progress.start_timer()
        self._progress.set_status("处理中…", COLORS["accent"])
        if self._log_cb:
            self._log_cb(f"开始处理: {os.path.basename(input_path)}")

        # Launch worker thread
        self._worker_thread = threading.Thread(
            target=self._process_worker,
            args=(input_path, output_dir, settings),
            daemon=True,
        )
        self._worker_thread.start()

    def _process_worker(
        self, input_path: str, output_dir: str, settings: dict[str, Any],
    ) -> None:
        """Background worker that runs the FFmpeg engine."""
        filename = os.path.basename(input_path)
        try:
            def progress_cb(pct: float) -> None:
                if self._cancel_event.is_set():
                    return
                # Convert 0-100 to 0-1 for progress panel
                self.after(0, self._progress.update_file_progress, pct / 100.0, filename)

            # Build output path with correct format extension
            fmt_key = settings.get("format", "MP4")
            ext = VIDEO_FORMATS.get(fmt_key, ".mp4")
            if not ext.startswith("."):
                ext = "." + ext
            base_name = os.path.splitext(filename)[0]
            target_path = os.path.join(output_dir, base_name + ext)
            if os.path.abspath(target_path) == os.path.abspath(input_path):
                target_path = os.path.join(output_dir, f"{base_name}_out{ext}")
            output_path = ensure_unique_filename(target_path)

            # Resolve display names to ffmpeg values
            resolved = self._resolve_settings(settings)

            success = self._engine.run(
                input_path=input_path,
                output_path=output_path,
                settings=resolved,
                progress_callback=progress_cb,
                cancel_event=self._cancel_event,
            )

            if self._cancel_event.is_set():
                self.after(0, self._on_cancelled)
            elif success:
                self.after(0, self._on_completed)
            else:
                self.after(0, self._on_error, "FFmpeg 处理失败")

        except Exception as exc:
            self.after(0, self._on_error, str(exc))

    def _on_completed(self) -> None:
        self._processing = False
        self._progress.stop_timer()
        self._progress.update_file_progress(1.0, os.path.basename(self._input_var.get()))
        self._progress.update_overall_progress(1, 1)
        self._progress.set_status("✔ 已完成", COLORS["success"])
        if self._log_cb:
            self._log_cb("处理完成！", "success")
        self._start_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")

    def _on_cancelled(self) -> None:
        self._processing = False
        self._progress.stop_timer()
        self._progress.set_status("已取消", COLORS["warning"])
        if self._log_cb:
            self._log_cb("处理已取消。", "warning")
        self._start_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")

    def _on_error(self, error_msg: str) -> None:
        self._processing = False
        self._progress.stop_timer()
        self._progress.set_status("✖ 出错", COLORS["error"])
        if self._log_cb:
            self._log_cb(f"错误: {error_msg}", "error")
        self._start_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")

    def on_cancel(self) -> None:
        """Signal the background worker to cancel."""
        if self._processing:
            self._cancel_event.set()
            if self._log_cb:
                self._log_cb("正在取消…", "warning")

    @staticmethod
    def _resolve_settings(settings: dict[str, Any]) -> dict[str, Any]:
        """Convert display-name settings to ffmpeg-compatible values."""
        resolved = dict(settings)
        vcodec_key = settings.get("video_codec", "H.264")
        resolved["video_codec"] = VIDEO_CODECS.get(vcodec_key, vcodec_key)
        acodec_key = settings.get("audio_codec", "AAC")
        resolved["audio_codec"] = AUDIO_CODECS.get(acodec_key, acodec_key)
        atrack_key = settings.get("audio_track", "保留所有音轨 (Keep All)")
        resolved["audio_track"] = AUDIO_TRACK_MODES.get(atrack_key, "all")
        res_key = settings.get("resolution", "原始 (Original)")
        resolved["resolution"] = RESOLUTIONS.get(res_key, None)
        fps_key = settings.get("framerate", "原始 (Original)")
        resolved["framerate"] = FRAME_RATES.get(fps_key, None)
        if not settings.get("trim_enabled", False):
            resolved["start_time"] = None
            resolved["end_time"] = None
        else:
            resolved["start_time"] = settings.get("start_time") or None
            resolved["end_time"] = settings.get("end_time") or None
        return resolved

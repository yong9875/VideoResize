"""Batch-processing mode UI.

Scans a directory for video files, displays a selectable file list,
and processes all checked files sequentially in a background thread.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any

import customtkinter

from core.presets import SUPPORTED_INPUT_EXTENSIONS, VIDEO_FORMATS, VIDEO_CODECS, AUDIO_CODECS, AUDIO_TRACK_MODES, RESOLUTIONS, FRAME_RATES
from utils.helpers import parse_time, ensure_unique_filename

from ui.progress_panel import ProgressPanel
from ui.settings_panel import SettingsPanel
from ui.theme import COLORS, FONTS, PADDING


class _FileEntry:
    """Internal bookkeeping for a single video file in the scan list."""

    __slots__ = ("path", "size_mb", "var", "checkbox")

    def __init__(self, path: Path, size_mb: float) -> None:
        self.path = path
        self.size_mb = size_mb
        self.var = customtkinter.BooleanVar(value=True)
        self.checkbox: customtkinter.CTkCheckBox | None = None


class BatchModeFrame(customtkinter.CTkScrollableFrame):
    """Scrollable full-screen frame for batch-processing multiple video files."""

    def __init__(self, parent: Any, log_callback: Any = None, **kwargs: Any) -> None:
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._engine: Any | None = None
        self._processing = False
        self._cancel_event = threading.Event()
        self._worker_thread: threading.Thread | None = None
        self._file_entries: list[_FileEntry] = []
        self._log_cb = log_callback

        # Variables
        self._input_dir_var = customtkinter.StringVar()
        self._output_dir_var = customtkinter.StringVar()

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        pad_s = PADDING["section"]
        pad_w = PADDING["widget"]

        self.columnconfigure(0, weight=1)

        row = 0

        # ===== Directory input / output section =====
        dir_frame = customtkinter.CTkFrame(
            self, fg_color=COLORS["bg_dark"],
            corner_radius=12, border_width=1, border_color=COLORS["border"],
        )
        dir_frame.grid(row=row, column=0, padx=pad_s, pady=(pad_s, pad_w), sticky="ew")
        dir_frame.columnconfigure(1, weight=1)
        row += 1

        # Input directory
        customtkinter.CTkLabel(
            dir_frame, text="📂 输入文件夹:", font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).grid(row=0, column=0, padx=(pad_s, pad_w), pady=(pad_s, pad_w // 2), sticky="e")

        self._input_entry = customtkinter.CTkEntry(
            dir_frame, textvariable=self._input_dir_var,
            font=FONTS["body"], fg_color=COLORS["bg_medium"],
            border_color=COLORS["border"], text_color=COLORS["text_primary"],
        )
        self._input_entry.grid(
            row=0, column=1, padx=0, pady=(pad_s, pad_w // 2), sticky="ew",
        )

        customtkinter.CTkButton(
            dir_frame, text="浏览", width=70, font=FONTS["body"],
            fg_color=COLORS["bg_light"], hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"], corner_radius=8,
            command=self.on_browse_input,
        ).grid(row=0, column=2, padx=(pad_w, pad_s), pady=(pad_s, pad_w // 2))

        # Output directory
        customtkinter.CTkLabel(
            dir_frame, text="📁 输出目录:", font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).grid(row=1, column=0, padx=(pad_s, pad_w), pady=(pad_w // 2, pad_s), sticky="e")

        self._output_entry = customtkinter.CTkEntry(
            dir_frame, textvariable=self._output_dir_var,
            font=FONTS["body"], fg_color=COLORS["bg_medium"],
            border_color=COLORS["border"], text_color=COLORS["text_primary"],
        )
        self._output_entry.grid(
            row=1, column=1, padx=0, pady=(pad_w // 2, pad_s), sticky="ew",
        )

        customtkinter.CTkButton(
            dir_frame, text="浏览", width=70, font=FONTS["body"],
            fg_color=COLORS["bg_light"], hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"], corner_radius=8,
            command=self.on_browse_output,
        ).grid(row=1, column=2, padx=(pad_w, pad_s), pady=(pad_w // 2, pad_s))

        # ===== File list section =====
        list_frame = customtkinter.CTkFrame(
            self, fg_color=COLORS["bg_dark"],
            corner_radius=12, border_width=1, border_color=COLORS["border"],
        )
        list_frame.grid(row=row, column=0, padx=pad_s, pady=pad_w, sticky="ew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(1, weight=1)
        row += 1

        # Scan header
        scan_header = customtkinter.CTkFrame(list_frame, fg_color="transparent")
        scan_header.grid(row=0, column=0, padx=pad_s, pady=(pad_s, pad_w), sticky="ew")
        scan_header.columnconfigure(1, weight=1)

        self._scan_btn = customtkinter.CTkButton(
            scan_header, text="🔍 扫描文件", font=FONTS["body"],
            fg_color=COLORS["bg_light"], hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"], corner_radius=8,
            width=120, command=self.on_scan,
        )
        self._scan_btn.grid(row=0, column=0, sticky="w")

        self._file_count_label = customtkinter.CTkLabel(
            scan_header, text="未扫描", font=FONTS["small"],
            text_color=COLORS["text_dim"],
        )
        self._file_count_label.grid(row=0, column=1, padx=(pad_w, 0), sticky="w")

        # Select-all / deselect-all buttons
        sel_frame = customtkinter.CTkFrame(scan_header, fg_color="transparent")
        sel_frame.grid(row=0, column=2, sticky="e")

        customtkinter.CTkButton(
            sel_frame, text="全选", width=50, height=26, font=FONTS["small"],
            fg_color=COLORS["bg_medium"], hover_color=COLORS["bg_light"],
            text_color=COLORS["text_secondary"], corner_radius=6,
            command=self._select_all,
        ).grid(row=0, column=0, padx=2)

        customtkinter.CTkButton(
            sel_frame, text="全不选", width=60, height=26, font=FONTS["small"],
            fg_color=COLORS["bg_medium"], hover_color=COLORS["bg_light"],
            text_color=COLORS["text_secondary"], corner_radius=6,
            command=self._deselect_all,
        ).grid(row=0, column=1, padx=2)

        # Scrollable file list
        self._file_list = customtkinter.CTkScrollableFrame(
            list_frame,
            fg_color=COLORS["bg_medium"],
            corner_radius=8,
            height=150,
        )
        self._file_list.grid(
            row=1, column=0,
            padx=pad_s, pady=(0, pad_s), sticky="ew",
        )
        self._file_list.columnconfigure(0, weight=1)

        # ===== Action buttons =====
        btn_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=row, column=0, padx=pad_s, pady=pad_w, sticky="ew")
        btn_frame.columnconfigure(0, weight=1)
        row += 1

        self._start_btn = customtkinter.CTkButton(
            btn_frame, text="▶ 批量处理", font=FONTS["heading"],
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"], corner_radius=10,
            height=42, command=self.on_start_batch,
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
        """Open directory dialog for input folder, then auto-scan."""
        path = filedialog.askdirectory(title="选择输入文件夹")
        if path:
            self._input_dir_var.set(path)
            if not self._output_dir_var.get():
                self._output_dir_var.set(path)
            self.on_scan()

    def on_browse_output(self) -> None:
        """Open directory dialog for the output folder."""
        path = filedialog.askdirectory(title="选择输出目录")
        if path:
            self._output_dir_var.set(path)

    # ------------------------------------------------------------------
    # Scanning
    # ------------------------------------------------------------------
    def on_scan(self) -> None:
        """Scan the input directory for video files and populate the list."""
        input_dir = self._input_dir_var.get().strip()
        if not input_dir or not os.path.isdir(input_dir):
            messagebox.showwarning("输入错误", "请选择有效的输入文件夹。")
            return

        # Clear previous entries
        for widget in self._file_list.winfo_children():
            widget.destroy()
        self._file_entries.clear()

        # Scan
        dir_path = Path(input_dir)
        video_files: list[Path] = sorted(
            f for f in dir_path.iterdir()
            if f.is_file() and f.suffix.lower() in set(SUPPORTED_INPUT_EXTENSIONS)
        )

        if not video_files:
            self._file_count_label.configure(
                text="未找到视频文件", text_color=COLORS["warning"],
            )
            return

        for idx, vf in enumerate(video_files):
            size_mb = vf.stat().st_size / (1024 * 1024)
            entry = _FileEntry(vf, size_mb)

            cb = customtkinter.CTkCheckBox(
                self._file_list,
                text=f"{vf.name}  ({size_mb:.1f} MB)",
                variable=entry.var,
                font=FONTS["small"],
                text_color=COLORS["text_primary"],
                fg_color=COLORS["accent"],
                hover_color=COLORS["accent_hover"],
                border_color=COLORS["border"],
            )
            cb.grid(row=idx, column=0, padx=PADDING["widget"], pady=2, sticky="w")
            entry.checkbox = cb
            self._file_entries.append(entry)

        count = len(self._file_entries)
        total_mb = sum(e.size_mb for e in self._file_entries)
        self._file_count_label.configure(
            text=f"找到 {count} 个视频文件 ({total_mb:.1f} MB)",
            text_color=COLORS["success"],
        )
        if self._log_cb:
            self._log_cb(f"扫描完成: 找到 {count} 个视频文件")

    def _select_all(self) -> None:
        for entry in self._file_entries:
            entry.var.set(True)

    def _deselect_all(self) -> None:
        for entry in self._file_entries:
            entry.var.set(False)

    # ------------------------------------------------------------------
    # Processing
    # ------------------------------------------------------------------
    def set_engine(self, engine: Any) -> None:
        """Set the FFmpegEngine instance to use for processing."""
        self._engine = engine

    def on_start_batch(self) -> None:
        """Validate and start batch processing in a background thread."""
        output_dir = self._output_dir_var.get().strip()

        # Gather selected files
        selected = [e for e in self._file_entries if e.var.get()]
        if not selected:
            messagebox.showwarning("输入错误", "没有选择要处理的文件。")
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

        if self._engine is None:
            messagebox.showerror("错误", "处理引擎未初始化。")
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

        # Prepare UI
        self._processing = True
        self._cancel_event.clear()
        self._start_btn.configure(state="disabled")
        self._cancel_btn.configure(state="normal")
        self._progress.reset()
        self._progress.start_timer()
        self._progress.set_status("处理中…", COLORS["accent"])
        if self._log_cb:
            self._log_cb(f"开始批量处理 {len(selected)} 个文件")

        paths = [e.path for e in selected]

        self._worker_thread = threading.Thread(
            target=self._batch_worker,
            args=(paths, output_dir, settings),
            daemon=True,
        )
        self._worker_thread.start()

    def _batch_worker(
        self,
        paths: list[Path],
        output_dir: str,
        settings: dict[str, Any],
    ) -> None:
        """Background worker: process files sequentially."""
        total = len(paths)
        completed = 0

        for idx, filepath in enumerate(paths):
            if self._cancel_event.is_set():
                break

            filename = filepath.name
            if self._log_cb:
                self.after(0, self._log_cb, f"[{idx + 1}/{total}] 处理: {filename}")
            self.after(0, self._progress.update_overall_progress, idx, total)

            try:
                def progress_cb(pct: float, _fn: str = filename) -> None:
                    if self._cancel_event.is_set():
                        return
                    # Convert 0-100 to 0-1 for progress panel
                    self.after(0, self._progress.update_file_progress, pct / 100.0, _fn)

                # Build output path with correct format extension
                fmt_key = settings.get("format", "MP4")
                ext = VIDEO_FORMATS.get(fmt_key, ".mp4")
                if not ext.startswith("."):
                    ext = "." + ext
                out_name = filepath.stem + ext
                target_path = os.path.join(output_dir, out_name)
                if os.path.abspath(target_path) == os.path.abspath(str(filepath)):
                    target_path = os.path.join(output_dir, f"{filepath.stem}_out{ext}")
                output_path = ensure_unique_filename(target_path)

                # Resolve display names to ffmpeg values
                resolved = self._resolve_settings(settings)

                success = self._engine.run(
                    input_path=str(filepath),
                    output_path=output_path,
                    settings=resolved,
                    progress_callback=progress_cb,
                    cancel_event=self._cancel_event,
                )
                if not success and not self._cancel_event.is_set():
                    raise RuntimeError(f"FFmpeg 处理失败: {filename}")

                if not self._cancel_event.is_set():
                    completed += 1
                    if self._log_cb:
                        self.after(0, self._log_cb, f"✔ 完成: {filename}", "success")

            except Exception as exc:
                if self._log_cb:
                    self.after(0, self._log_cb, f"✖ 错误 ({filename}): {exc}", "error")

        # Final status
        if self._cancel_event.is_set():
            self.after(0, self._on_batch_cancelled, completed, total)
        else:
            self.after(0, self._on_batch_completed, completed, total)

    def _on_batch_completed(self, completed: int, total: int) -> None:
        self._processing = False
        self._progress.stop_timer()
        self._progress.update_overall_progress(total, total)
        self._progress.update_file_progress(1.0, "完成")
        self._progress.set_status(
            f"✔ 已完成 {completed}/{total} 文件", COLORS["success"],
        )
        if self._log_cb:
            self._log_cb(f"批量处理完成: {completed}/{total} 成功", "success")
        self._start_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")

    def _on_batch_cancelled(self, completed: int, total: int) -> None:
        self._processing = False
        self._progress.stop_timer()
        self._progress.update_overall_progress(completed, total)
        self._progress.set_status(
            f"已取消 ({completed}/{total} 已完成)", COLORS["warning"],
        )
        if self._log_cb:
            self._log_cb(f"批量处理已取消 ({completed}/{total} 已完成)", "warning")
        self._start_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")

    @staticmethod
    def _resolve_settings(settings: dict[str, Any]) -> dict[str, Any]:
        """Convert display-name settings to ffmpeg-compatible values."""
        resolved = dict(settings)
        # Video codec: display name -> ffmpeg codec
        vcodec_key = settings.get("video_codec", "H.264")
        resolved["video_codec"] = VIDEO_CODECS.get(vcodec_key, vcodec_key)
        # Audio codec
        acodec_key = settings.get("audio_codec", "AAC")
        resolved["audio_codec"] = AUDIO_CODECS.get(acodec_key, acodec_key)
        # Audio track mode
        atrack_key = settings.get("audio_track", "保留所有音轨 (Keep All)")
        resolved["audio_track"] = AUDIO_TRACK_MODES.get(atrack_key, "all")
        # Resolution: display name -> tuple or None
        res_key = settings.get("resolution", "原始 (Original)")
        resolved["resolution"] = RESOLUTIONS.get(res_key, None)
        # Frame rate: display name -> int or None
        fps_key = settings.get("framerate", "原始 (Original)")
        resolved["framerate"] = FRAME_RATES.get(fps_key, None)
        # Trim times
        if not settings.get("trim_enabled", False):
            resolved["start_time"] = None
            resolved["end_time"] = None
        else:
            resolved["start_time"] = settings.get("start_time") or None
            resolved["end_time"] = settings.get("end_time") or None
        return resolved

    def on_cancel(self) -> None:
        """Signal the background worker to cancel after the current file."""
        if self._processing:
            self._cancel_event.set()
            if self._log_cb:
                self._log_cb("正在取消批量处理…", "warning")

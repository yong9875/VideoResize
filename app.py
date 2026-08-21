"""
VideoResize 主应用窗口
Main application window for VideoResize

Integrates all UI components and the FFmpeg engine into a cohesive application.
"""

import customtkinter as ctk
import os
import sys
import threading
from tkinter import messagebox

from ui.theme import COLORS, FONTS, PADDING, apply_theme
from ui.single_mode import SingleModeFrame
from ui.batch_mode import BatchModeFrame
from ui.log_panel import LogPanel
from core.ffmpeg_engine import FFmpegEngine
from utils.helpers import get_ffmpeg_path


class VideoResizeApp(ctk.CTk):
    """
    VideoResize 主应用窗口类
    Main application window class
    """

    APP_TITLE = "🎬 VideoResize - 视频处理工具"
    APP_VERSION = "1.0.0"
    MIN_WIDTH = 700
    MIN_HEIGHT = 500

    def __init__(self):
        super().__init__()

        # Apply dark theme
        apply_theme(self)

        # Window configuration
        self.title(self.APP_TITLE)
        self.geometry("800x560")
        self.minsize(self.MIN_WIDTH, self.MIN_HEIGHT)
        self.configure(fg_color=COLORS["bg_dark"])

        # Try to set icon
        icon_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "assets", "icon.ico"
        )
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)

        # Initialize FFmpeg engine
        self.engine = None
        self._init_engine()

        # Build UI
        self._build_ui()

        # Center window on screen
        self._center_window()

    def _init_engine(self):
        """初始化 FFmpeg 引擎 / Initialize FFmpeg engine."""
        try:
            ffmpeg_path, ffprobe_path = get_ffmpeg_path()
            if ffmpeg_path and ffprobe_path:
                self.engine = FFmpegEngine(ffmpeg_path, ffprobe_path)
                return
        except Exception:
            pass

        # FFmpeg not found - will show warning in UI
        self.engine = None

    def _build_ui(self):
        """构建主界面 / Build the main UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)  # Main content area expands
        self.grid_rowconfigure(2, weight=0)  # Log panel fixed

        # ── Header ──
        self._build_header()

        # ── FFmpeg Warning (if needed) ──
        if self.engine is None:
            self._build_ffmpeg_warning()

        # ── Tab View (Main Content) ──
        self._build_tabs()

        # ── Log Panel ──
        self._build_log()

    def _build_header(self):
        """构建标题栏 / Build the header bar."""
        header_frame = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_medium"],
            corner_radius=0,
            height=56,
        )
        header_frame.grid(row=0, column=0, sticky="ew")
        header_frame.grid_columnconfigure(1, weight=1)
        header_frame.grid_propagate(False)

        # App icon + title
        title_label = ctk.CTkLabel(
            header_frame,
            text="  🎬 VideoResize",
            font=COLORS.get("_title_font", FONTS["title"]),
            text_color=COLORS["accent"],
            anchor="w",
        )
        title_label.grid(row=0, column=0, padx=(20, 10), pady=12, sticky="w")

        # Subtitle
        subtitle_label = ctk.CTkLabel(
            header_frame,
            text="便携式视频处理工具  |  Portable Video Processor",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        )
        subtitle_label.grid(row=0, column=1, padx=5, pady=12, sticky="w")

        # Version
        version_label = ctk.CTkLabel(
            header_frame,
            text=f"v{self.APP_VERSION}",
            font=FONTS["small"],
            text_color=COLORS["text_dim"],
            anchor="e",
        )
        version_label.grid(row=0, column=2, padx=(5, 20), pady=12, sticky="e")

    def _build_ffmpeg_warning(self):
        """构建 FFmpeg 缺失警告 / Build FFmpeg missing warning."""
        warning_frame = ctk.CTkFrame(
            self,
            fg_color="#3E2723",
            corner_radius=8,
        )
        warning_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=(60, 0))
        warning_frame.grid_columnconfigure(0, weight=1)

        warning_text = (
            "⚠️ 未找到 FFmpeg！请将 ffmpeg.exe 和 ffprobe.exe 放入程序目录下的 ffmpeg/ 文件夹中。\n"
            "    下载地址: https://www.gyan.dev/ffmpeg/builds/ (选择 release essentials)"
        )
        warning_label = ctk.CTkLabel(
            warning_frame,
            text=warning_text,
            font=FONTS["body"],
            text_color=COLORS["warning"],
            anchor="w",
            justify="left",
        )
        warning_label.grid(row=0, column=0, padx=15, pady=10, sticky="ew")

    def _build_tabs(self):
        """构建选项卡视图 / Build the tabbed view."""
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=COLORS["bg_dark"],
            segmented_button_fg_color=COLORS["bg_medium"],
            segmented_button_selected_color=COLORS["accent"],
            segmented_button_selected_hover_color=COLORS["accent_hover"],
            segmented_button_unselected_color=COLORS["bg_medium"],
            segmented_button_unselected_hover_color=COLORS["bg_light"],
            text_color=COLORS["text_primary"],
            corner_radius=10,
        )
        self.tabview.grid(
            row=1, column=0, sticky="nsew", padx=15, pady=(10, 5)
        )

        # Create tabs
        tab_single = self.tabview.add("📄 单文件模式")
        tab_batch = self.tabview.add("📁 批量处理模式")

        # Configure tab content to expand
        tab_single.grid_columnconfigure(0, weight=1)
        tab_single.grid_rowconfigure(0, weight=1)
        tab_batch.grid_columnconfigure(0, weight=1)
        tab_batch.grid_rowconfigure(0, weight=1)

        # Create mode frames
        self.single_mode = SingleModeFrame(
            tab_single,
            log_callback=self._log,
        )
        self.single_mode.grid(row=0, column=0, sticky="nsew")

        self.batch_mode = BatchModeFrame(
            tab_batch,
            log_callback=self._log,
        )
        self.batch_mode.grid(row=0, column=0, sticky="nsew")

        # Set engine reference
        if self.engine:
            self.single_mode.set_engine(self.engine)
            self.batch_mode.set_engine(self.engine)

        # Set default tab
        self.tabview.set("📄 单文件模式")

    def _build_log(self):
        """构建日志面板 / Build the log panel."""
        self.log_panel = LogPanel(self)
        # 日志面板默认隐藏，用户不需要关注处理细节
        # self.log_panel.grid(
        #     row=2, column=0, sticky="ew", padx=15, pady=(5, 15)
        # )

        # Initial log message
        if self.engine:
            self.log_panel.log("✅ FFmpeg 引擎已就绪", level="success")
        else:
            self.log_panel.log(
                "❌ FFmpeg 未找到，请下载并放入 ffmpeg/ 目录", level="error"
            )
        self.log_panel.log("🎬 VideoResize 已启动，欢迎使用！", level="info")

    def _log(self, message: str, level: str = "info"):
        """
        日志回调函数 / Log callback function.
        Used by mode frames to send log messages.
        """
        if hasattr(self, "log_panel"):
            self.log_panel.log(message, level=level)

    def _center_window(self):
        """将窗口居中显示 / Center the window on screen."""
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        window_width = self.winfo_width()
        window_height = self.winfo_height()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.geometry(f"+{x}+{y}")

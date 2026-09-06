"""Settings panel for video processing configuration.

Provides a simplified iOS-like interface grouped by primary goals,
with an expandable advanced settings section.
"""

from __future__ import annotations

import json
import os
from typing import Any, Callable

import customtkinter

from core.presets import (
    AUDIO_CODECS,
    AUDIO_TRACK_MODES,
    FRAME_RATES,
    RESOLUTIONS,
    SPLIT_DURATIONS,
    VIDEO_CODECS,
    VIDEO_FORMATS,
)
from ui.theme import COLORS, FONTS, PADDING
from utils.helpers import normalize_time_str

CONFIG_FILE = os.path.expanduser("~/.videoresize.json")

def _load_saved_format() -> str:
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f).get("format", "MP4")
    except Exception:
        pass
    return "MP4"

def _save_format(fmt: str) -> None:
    try:
        config = {}
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
        config["format"] = fmt
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f)
    except Exception:
        pass

class SettingsPanel(customtkinter.CTkFrame):
    """Grouped settings panel with mode-first design and advanced collapsible section."""

    # Defaults -----------------------------------------------------------------
    _DEFAULT_FORMAT = _load_saved_format()
    _DEFAULT_VIDEO_CODEC = "H.264"
    _DEFAULT_AUDIO_CODEC = "AAC"
    _DEFAULT_AUDIO_TRACK = "保留所有音轨 (Keep All)"
    _DEFAULT_CRF = 23
    _DEFAULT_RESOLUTION = "原始 (Original)"
    _DEFAULT_FRAMERATE = "原始 (Original)"

    def __init__(
        self,
        parent: Any,
        settings_changed_callback: Callable[[], None] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            parent,
            fg_color=COLORS["bg_dark"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self._callback = settings_changed_callback
        self._advanced_visible = False

        # ----- Variables -----
        self._format_var = customtkinter.StringVar(value=self._DEFAULT_FORMAT)
        self._vcodec_var = customtkinter.StringVar(value=self._DEFAULT_VIDEO_CODEC)
        self._acodec_var = customtkinter.StringVar(value=self._DEFAULT_AUDIO_CODEC)
        self._atrack_var = customtkinter.StringVar(value=self._DEFAULT_AUDIO_TRACK)
        self._crf_var = customtkinter.IntVar(value=self._DEFAULT_CRF)
        self._resolution_var = customtkinter.StringVar(value=self._DEFAULT_RESOLUTION)
        self._framerate_var = customtkinter.StringVar(value=self._DEFAULT_FRAMERATE)
        self._process_mode_var = customtkinter.StringVar(value="视频压缩 (Compress)")
        self._split_method_var = customtkinter.StringVar(value="按固定时长")
        self._split_duration_var = customtkinter.StringVar(value=list(SPLIT_DURATIONS.keys())[0])
        self._split_parts_var = customtkinter.StringVar(value="5")
        self._start_time_var = customtkinter.StringVar(value="")
        self._end_time_var = customtkinter.StringVar(value="")

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _get_split_parts(self) -> int:
        try:
            val = int(self._split_parts_var.get())
            return max(2, val)
        except ValueError:
            return 2

    def _build_ui(self) -> None:
        pad_s = PADDING["section"]
        pad_w = PADDING["widget"]

        self.columnconfigure(0, weight=1)

        # 1. Top-Level Mode Selector (Segmented Control)
        mode_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        mode_frame.grid(row=0, column=0, padx=pad_s, pady=(pad_s, pad_w), sticky="ew")
        mode_frame.columnconfigure(0, weight=1)

        self._mode_selector = customtkinter.CTkSegmentedButton(
            mode_frame,
            values=["视频压缩 (Compress)", "等分切割 (Split)", "片段截取 (Trim)"],
            variable=self._process_mode_var,
            command=self._on_mode_changed,
            font=FONTS["heading"],
            selected_color=COLORS["accent"],
            selected_hover_color=COLORS["accent_hover"],
            unselected_color=COLORS["bg_medium"],
            unselected_hover_color=COLORS["bg_light"],
            text_color=COLORS["text_primary"],
        )
        self._mode_selector.grid(row=0, column=0, sticky="ew")

        # 2. Core Settings Area (Dynamic)
        self._core_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self._core_frame.grid(row=1, column=0, padx=pad_s, pady=0, sticky="ew")
        self._core_frame.columnconfigure(0, weight=0, minsize=100)
        self._core_frame.columnconfigure(1, weight=1)
        
        self._build_core_elements()

        # 3. Shared Settings Area (Always Visible)
        self._shared_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self._shared_frame.grid(row=2, column=0, padx=pad_s, pady=(pad_w, 0), sticky="ew")
        self._shared_frame.columnconfigure(0, weight=0, minsize=100)
        self._shared_frame.columnconfigure(1, weight=1)
        
        lbl_res, menu_res = self._create_option_row(
            self._shared_frame, "分辨率:", self._resolution_var, list(RESOLUTIONS.keys())
        )
        lbl_res.grid(row=0, column=0, padx=(pad_s, pad_w), pady=(pad_w, pad_w // 2), sticky="e")
        menu_res.grid(row=0, column=1, padx=(0, pad_s), pady=(pad_w, pad_w // 2), sticky="w")
        
        lbl_format, menu_format = self._create_option_row(
            self._shared_frame, "输出格式:", self._format_var, list(VIDEO_FORMATS.keys()), command=self._on_format_changed
        )
        lbl_format.grid(row=1, column=0, padx=(pad_s, pad_w), pady=(pad_w // 2, pad_w), sticky="e")
        menu_format.grid(row=1, column=1, padx=(0, pad_s), pady=(pad_w // 2, pad_w), sticky="w")

        # 4. Advanced Settings Toggle
        self._advanced_toggle_btn = customtkinter.CTkButton(
            self,
            text="⚙ 展开高级设置",
            font=FONTS["body"],
            fg_color="transparent",
            hover_color=COLORS["bg_medium"],
            text_color=COLORS["text_secondary"],
            anchor="center",
            height=32,
            command=self._toggle_advanced,
        )
        self._advanced_toggle_btn.grid(row=3, column=0, padx=pad_s, pady=(pad_s, 0), sticky="ew")

        # 5. Advanced Settings Area
        self._adv_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self._adv_frame.columnconfigure(0, weight=0, minsize=100)
        self._adv_frame.columnconfigure(1, weight=1)
        
        self._build_advanced_elements()

        self._on_mode_changed(self._process_mode_var.get())

    def _build_core_elements(self) -> None:
        parent = self._core_frame
        
        # --- Compress UI ---
        self._compress_widgets = []
        
        row = 0
        lbl_crf = customtkinter.CTkLabel(parent, text="画质(CRF):", font=FONTS["body"], text_color=COLORS["text_secondary"])
        slider_frame = customtkinter.CTkFrame(parent, fg_color="transparent")
        slider_frame.columnconfigure(0, weight=1)
        
        self._crf_slider = customtkinter.CTkSlider(
            slider_frame, from_=0, to=51, number_of_steps=51, variable=self._crf_var,
            fg_color=COLORS["bg_light"], progress_color=COLORS["accent"], button_color=COLORS["accent"], button_hover_color=COLORS["accent_hover"],
            width=180, command=self._on_crf_changed
        )
        self._crf_slider.grid(row=0, column=0, sticky="ew")
        
        self._crf_label = customtkinter.CTkLabel(slider_frame, text=str(self._DEFAULT_CRF), font=FONTS["body"], text_color=COLORS["accent"], width=36)
        self._crf_label.grid(row=0, column=1, padx=(PADDING["widget"], 0))
        
        self._btn_reset_crf = customtkinter.CTkButton(
            slider_frame, text="恢复默认", font=FONTS["small"], width=60, height=24,
            fg_color=COLORS["bg_medium"], hover_color=COLORS["bg_light"], text_color=COLORS["text_secondary"], command=self._reset_crf
        )
        self._btn_reset_crf.grid(row=0, column=2, padx=(PADDING["widget"], 0))
        
        hint_label = customtkinter.CTkLabel(slider_frame, text="(数值越大文件越小，画质越模糊)", font=FONTS["small"], text_color=COLORS["text_dim"])
        hint_label.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 0))
        
        self._compress_widgets.extend([(lbl_crf, 0, 0), (slider_frame, 0, 1)])

        # --- Split UI ---
        self._split_widgets = []
        
        lbl_split_method, menu_split_method = self._create_option_row(
            parent, "切割方式:", self._split_method_var, ["按固定时长", "按等份数量"], command=self._on_split_method_changed
        )
        self._split_widgets.extend([(lbl_split_method, 0, 0), (menu_split_method, 0, 1)])
        
        self._lbl_split, self._menu_split = self._create_option_row(
            parent, "每段时长:", self._split_duration_var, list(SPLIT_DURATIONS.keys())
        )
        
        self._lbl_split_parts = customtkinter.CTkLabel(parent, text="切割份数:", font=FONTS["body"], text_color=COLORS["text_secondary"])
        self._combo_split_parts = customtkinter.CTkComboBox(
            parent, variable=self._split_parts_var, values=["2", "3", "4", "5", "6", "8", "10"],
            font=FONTS["body"], dropdown_font=FONTS["body"], fg_color=COLORS["bg_medium"],
            button_color=COLORS["bg_light"], button_hover_color=COLORS["accent_hover"],
            dropdown_fg_color=COLORS["bg_medium"], dropdown_hover_color=COLORS["bg_light"],
            text_color=COLORS["text_primary"], dropdown_text_color=COLORS["text_primary"],
            border_color=COLORS["border"], corner_radius=8, width=220, command=lambda _v: self._fire_callback()
        )
        self._combo_split_parts.bind("<Return>", lambda e: self._fire_callback())

        # --- Trim UI ---
        self._trim_widgets = []
        
        self._lbl_start = customtkinter.CTkLabel(parent, text="开始时间:", font=FONTS["body"], text_color=COLORS["text_secondary"])
        self._start_entry = customtkinter.CTkEntry(
            parent, textvariable=self._start_time_var, placeholder_text="00:00:00 (留空为片头)", font=FONTS["mono"],
            fg_color=COLORS["bg_medium"], border_color=COLORS["border"], text_color=COLORS["text_primary"], width=220
        )
        self._trim_widgets.extend([(self._lbl_start, 0, 0), (self._start_entry, 0, 1)])
        
        self._lbl_end = customtkinter.CTkLabel(parent, text="结束时间:", font=FONTS["body"], text_color=COLORS["text_secondary"])
        self._end_entry = customtkinter.CTkEntry(
            parent, textvariable=self._end_time_var, placeholder_text="00:00:14 (留空为片尾)", font=FONTS["mono"],
            fg_color=COLORS["bg_medium"], border_color=COLORS["border"], text_color=COLORS["text_primary"], width=220
        )
        self._trim_widgets.extend([(self._lbl_end, 1, 0), (self._end_entry, 1, 1)])

        trim_hint = customtkinter.CTkLabel(
            parent,
            text="💡 说明：格式为 时:分:秒 (如 00:00:14 代表前14秒，也可直接填纯秒数如 14)\n开始时间留空默认从 00:00:00 开始；结束时间留空默认截取到视频结束",
            font=FONTS["small"],
            text_color=COLORS["text_dim"],
            justify="left",
            anchor="w",
        )
        self._trim_widgets.append((trim_hint, 2, 1))

    def _build_advanced_elements(self) -> None:
        parent = self._adv_frame
        row = 0
        
        lbl_vcodec, menu_vcodec = self._create_option_row(parent, "视频编码:", self._vcodec_var, list(VIDEO_CODECS.keys()))
        lbl_vcodec.grid(row=row, column=0, padx=(PADDING["section"], PADDING["widget"]), pady=PADDING["widget"] // 2, sticky="e")
        menu_vcodec.grid(row=row, column=1, padx=(0, PADDING["section"]), pady=PADDING["widget"] // 2, sticky="w")
        row += 1
        
        lbl_acodec, menu_acodec = self._create_option_row(parent, "音频编码:", self._acodec_var, list(AUDIO_CODECS.keys()))
        lbl_acodec.grid(row=row, column=0, padx=(PADDING["section"], PADDING["widget"]), pady=PADDING["widget"] // 2, sticky="e")
        menu_acodec.grid(row=row, column=1, padx=(0, PADDING["section"]), pady=PADDING["widget"] // 2, sticky="w")
        row += 1
        
        lbl_atrack, self._atrack_menu = self._create_option_row(parent, "音轨处理:", self._atrack_var, list(AUDIO_TRACK_MODES.keys()))
        lbl_atrack.grid(row=row, column=0, padx=(PADDING["section"], PADDING["widget"]), pady=PADDING["widget"] // 2, sticky="e")
        self._atrack_menu.grid(row=row, column=1, padx=(0, PADDING["section"]), pady=PADDING["widget"] // 2, sticky="w")
        row += 1
        
        lbl_fps, menu_fps = self._create_option_row(parent, "帧率:", self._framerate_var, list(FRAME_RATES.keys()))
        lbl_fps.grid(row=row, column=0, padx=(PADDING["section"], PADDING["widget"]), pady=(PADDING["widget"] // 2, PADDING["section"]), sticky="e")
        menu_fps.grid(row=row, column=1, padx=(0, PADDING["section"]), pady=(PADDING["widget"] // 2, PADDING["section"]), sticky="w")

    def _create_option_row(
        self, parent: Any, label_text: str, variable: customtkinter.StringVar, values: list[str], command: Callable | None = None
    ) -> tuple[customtkinter.CTkLabel, customtkinter.CTkOptionMenu]:
        lbl = customtkinter.CTkLabel(parent, text=label_text, font=FONTS["body"], text_color=COLORS["text_secondary"])
        menu = customtkinter.CTkOptionMenu(
            parent, variable=variable, values=values, font=FONTS["body"], dropdown_font=FONTS["body"],
            fg_color=COLORS["bg_medium"], button_color=COLORS["bg_light"], button_hover_color=COLORS["accent_hover"],
            dropdown_fg_color=COLORS["bg_medium"], dropdown_hover_color=COLORS["bg_light"],
            text_color=COLORS["text_primary"], dropdown_text_color=COLORS["text_primary"],
            corner_radius=8, width=220, command=command if command else lambda _v: self._fire_callback()
        )
        return lbl, menu

    # ------------------------------------------------------------------
    # State Management & Callbacks
    # ------------------------------------------------------------------
    def _toggle_advanced(self) -> None:
        self._advanced_visible = not self._advanced_visible
        if self._advanced_visible:
            self._adv_frame.grid(row=4, column=0, padx=PADDING["section"], pady=(0, PADDING["section"]), sticky="ew")
            self._advanced_toggle_btn.configure(text="⚙ 收起高级设置")
        else:
            self._adv_frame.grid_remove()
            self._advanced_toggle_btn.configure(text="⚙ 展开高级设置")
            
    def _on_format_changed(self, value: str) -> None:
        _save_format(value)
        self._fire_callback()
            
    def _on_mode_changed(self, value: str) -> None:
        for widget in self._core_frame.winfo_children():
            widget.grid_remove()
            
        pad_s = PADDING["section"]
        pad_w = PADDING["widget"]

        if value == "视频压缩 (Compress)":
            for widget, r, c in self._compress_widgets:
                padx = (pad_s, pad_w) if c == 0 else (0, pad_s)
                widget.grid(row=r, column=c, padx=padx, pady=pad_w // 2, sticky="e" if c == 0 else "w")
                
            if self._vcodec_var.get() == "保留原始 (Copy)":
                self._vcodec_var.set(self._DEFAULT_VIDEO_CODEC)
                
        elif value == "等分切割 (Split)":
            for widget, r, c in self._split_widgets:
                if widget not in [self._lbl_split, self._menu_split, self._lbl_split_parts, self._combo_split_parts]:
                    padx = (pad_s, pad_w) if c == 0 else (0, pad_s)
                    widget.grid(row=r, column=c, padx=padx, pady=pad_w // 2, sticky="e" if c == 0 else "w")
            self._on_split_method_changed()
            
        elif value == "片段截取 (Trim)":
            for widget, r, c in self._trim_widgets:
                padx = (pad_s, pad_w) if c == 0 else (0, pad_s)
                widget.grid(row=r, column=c, padx=padx, pady=pad_w // 2, sticky="e" if c == 0 else "w")

        self._fire_callback()

    def _on_split_method_changed(self, value: str = "") -> None:
        if self._process_mode_var.get() != "等分切割 (Split)":
            return
            
        self._lbl_split.grid_remove()
        self._menu_split.grid_remove()
        self._lbl_split_parts.grid_remove()
        self._combo_split_parts.grid_remove()

        pad_s = PADDING["section"]
        pad_w = PADDING["widget"]

        if self._split_method_var.get() == "按固定时长":
            self._lbl_split.grid(row=1, column=0, padx=(pad_s, pad_w), pady=pad_w // 2, sticky="e")
            self._menu_split.grid(row=1, column=1, padx=(0, pad_s), pady=pad_w // 2, sticky="w")
        else:
            self._lbl_split_parts.grid(row=1, column=0, padx=(pad_s, pad_w), pady=pad_w // 2, sticky="e")
            self._combo_split_parts.grid(row=1, column=1, padx=(0, pad_s), pady=pad_w // 2, sticky="w")
            
        self._fire_callback()

    def _on_crf_changed(self, value: float) -> None:
        int_val = int(round(value))
        self._crf_var.set(int_val)
        self._crf_label.configure(text=str(int_val))
        self._fire_callback()

    def _reset_crf(self) -> None:
        self._crf_var.set(self._DEFAULT_CRF)
        self._crf_slider.set(self._DEFAULT_CRF)
        self._crf_label.configure(text=str(self._DEFAULT_CRF))
        self._fire_callback()

    def _fire_callback(self) -> None:
        if self._callback is not None:
            self._callback()

    def update_audio_tracks(self, audio_streams: list[dict] | None = None) -> None:
        """Update the audio track dropdown with dynamic track info."""
        if not audio_streams:
            options = list(AUDIO_TRACK_MODES.keys())
            self._atrack_menu.configure(values=options)
            if self._atrack_var.get() not in options:
                self._atrack_var.set(options[0])
            return

        options = []
        for stream in audio_streams:
            idx = stream.get("index", 0)
            codec = stream.get("codec", "unknown")
            lang = stream.get("language", "und")
            title = stream.get("title", "")
            
            desc = f"[Track {idx}] {codec}"
            if lang and lang != "und":
                desc += f" ({lang})"
            if title:
                desc += f" - {title}"
            options.append(desc)

        options.append("保留所有音轨 (Keep All)")
        options.append("删除所有音轨 (Remove All)")

        self._atrack_menu.configure(values=options)
        if self._atrack_var.get() not in options:
            self._atrack_var.set(options[0])

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def get_settings(self) -> dict[str, Any]:
        """Return current settings as a dictionary."""
        mode_map = {
            "视频压缩 (Compress)": "完整处理 (Full)",
            "等分切割 (Split)": "等分切割 (Split)",
            "片段截取 (Trim)": "截取片段 (Trim)"
        }
        process_mode = mode_map.get(self._process_mode_var.get(), "完整处理 (Full)")
        trim_enabled = (process_mode == "截取片段 (Trim)")

        return {
            "format": self._format_var.get(),
            "video_codec": self._vcodec_var.get(),
            "audio_codec": self._acodec_var.get(),
            "audio_track": self._atrack_var.get(),
            "crf": self._crf_var.get(),
            "resolution": self._resolution_var.get(),
            "framerate": self._framerate_var.get(),
            "process_mode": process_mode,
            "split_method": "parts" if self._split_method_var.get() == "按等份数量" else "duration",
            "split_duration": SPLIT_DURATIONS.get(self._split_duration_var.get(), 300),
            "split_parts": self._get_split_parts(),
            "start_time": normalize_time_str(self._start_time_var.get()),
            "end_time": normalize_time_str(self._end_time_var.get()),
            "trim_enabled": trim_enabled,
        }

    def reset_defaults(self) -> None:
        """Reset every setting to its factory default."""
        self._format_var.set(self._DEFAULT_FORMAT)
        self._vcodec_var.set(self._DEFAULT_VIDEO_CODEC)
        self._acodec_var.set(self._DEFAULT_AUDIO_CODEC)
        self._atrack_var.set(self._DEFAULT_AUDIO_TRACK)
        self._crf_var.set(self._DEFAULT_CRF)
        self._crf_slider.set(self._DEFAULT_CRF)
        self._crf_label.configure(text=str(self._DEFAULT_CRF))
        self._resolution_var.set(self._DEFAULT_RESOLUTION)
        self._framerate_var.set(self._DEFAULT_FRAMERATE)
        self._process_mode_var.set("视频压缩 (Compress)")
        self._split_method_var.set("按固定时长")
        self._split_duration_var.set(list(SPLIT_DURATIONS.keys())[0])
        self._split_parts_var.set("5")
        self._start_time_var.set("")
        self._end_time_var.set("")
        self._on_mode_changed("视频压缩 (Compress)")
        
        if self._advanced_visible:
            self._toggle_advanced()
            
        self._fire_callback()

"""Log panel for displaying timestamped processing messages.

Supports info / success / warning / error levels with colour coding,
auto-scrolling, and automatic trimming at 1 000 lines.
"""

from __future__ import annotations

import datetime
from typing import Any

import customtkinter

from ui.theme import COLORS, FONTS, PADDING

_MAX_LINES = 1000

_LEVEL_COLORS: dict[str, str] = {
    "info":    COLORS["text_primary"],
    "success": COLORS["success"],
    "warning": COLORS["warning"],
    "error":   COLORS["error"],
}


class LogPanel(customtkinter.CTkFrame):
    """Scrollable, colour-coded log output panel."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(
            parent,
            fg_color=COLORS["bg_dark"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self._line_count = 0
        self._is_expanded = False
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        pad_s = PADDING["section"]
        pad_w = PADDING["widget"]

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=0)  # Hidden by default

        # Header row
        header_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, padx=pad_s, pady=(pad_s, pad_w), sticky="ew")
        header_frame.columnconfigure(0, weight=1)

        self._toggle_btn = customtkinter.CTkButton(
            header_frame,
            text="▶ 显示处理日志",
            font=FONTS["heading"],
            fg_color="transparent",
            hover_color=COLORS["bg_light"],
            text_color=COLORS["accent"],
            anchor="w",
            command=self.toggle_log,
        )
        self._toggle_btn.grid(row=0, column=0, sticky="w")

        clear_btn = customtkinter.CTkButton(
            header_frame,
            text="清除",
            font=FONTS["small"],
            width=60,
            height=26,
            fg_color=COLORS["bg_medium"],
            hover_color=COLORS["bg_light"],
            text_color=COLORS["text_secondary"],
            corner_radius=6,
            command=self.clear,
        )
        clear_btn.grid(row=0, column=1, sticky="e")

        # Textbox
        self._textbox = customtkinter.CTkTextbox(
            self,
            font=FONTS["mono"],
            fg_color=COLORS["bg_medium"],
            text_color=COLORS["text_primary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=8,
            wrap="word",
            activate_scrollbars=True,
            state="disabled",
            height=120,
        )
        # Not gridded by default

        # Configure tag colours (underlying Tk text widget)
        for level, colour in _LEVEL_COLORS.items():
            self._textbox._textbox.tag_configure(level, foreground=colour)

    def toggle_log(self) -> None:
        """Toggle log visibility."""
        self._is_expanded = not self._is_expanded
        pad_s = PADDING["section"]

        if self._is_expanded:
            self._toggle_btn.configure(text="▼ 隐藏处理日志")
            self.rowconfigure(1, weight=1)
            self._textbox.grid(
                row=1, column=0,
                padx=pad_s, pady=(0, pad_s),
                sticky="nsew",
            )
        else:
            self._toggle_btn.configure(text="▶ 显示处理日志")
            self.rowconfigure(1, weight=0)
            self._textbox.grid_remove()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def log(self, message: str, level: str = "info") -> None:
        """Append a timestamped log entry.

        Args:
            message: The log text.
            level: One of ``'info'``, ``'success'``, ``'warning'``, ``'error'``.
        """
        level = level if level in _LEVEL_COLORS else "info"
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        prefix_map = {
            "info":    "ℹ",
            "success": "✔",
            "warning": "⚠",
            "error":   "✖",
        }
        prefix = prefix_map.get(level, "ℹ")
        line = f"[{timestamp}] {prefix} {message}\n"

        self._textbox.configure(state="normal")

        # Auto-trim if exceeding max lines
        self._line_count += 1
        if self._line_count > _MAX_LINES:
            self._textbox._textbox.delete("1.0", "2.0")
            self._line_count = _MAX_LINES

        # Insert with colour tag
        self._textbox._textbox.insert("end", line, level)
        self._textbox.configure(state="disabled")

        # Auto-scroll to bottom
        self._textbox._textbox.see("end")

    def clear(self) -> None:
        """Remove all log entries."""
        self._textbox.configure(state="normal")
        self._textbox._textbox.delete("1.0", "end")
        self._textbox.configure(state="disabled")
        self._line_count = 0

"""Progress panel with file-level and overall progress bars, status, and timer.

Used by both single-mode and batch-mode processing views.
"""

from __future__ import annotations

import time
from typing import Any

import customtkinter

from ui.theme import COLORS, FONTS, PADDING


class ProgressPanel(customtkinter.CTkFrame):
    """Displays current-file progress, overall batch progress, status, and elapsed time."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(
            parent,
            fg_color=COLORS["bg_dark"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self._timer_running = False
        self._start_time: float | None = None
        self._timer_after_id: str | None = None

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        pad_s = PADDING["section"]
        pad_w = PADDING["widget"]

        self.columnconfigure(0, weight=1)

        row = 0

        # Section header
        header = customtkinter.CTkLabel(
            self,
            text="📊 处理进度",
            font=FONTS["heading"],
            text_color=COLORS["accent"],
            anchor="w",
        )
        header.grid(
            row=row, column=0, padx=pad_s,
            pady=(pad_s, pad_w), sticky="w",
        )
        row += 1

        # --- Current file ---
        file_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        file_frame.grid(row=row, column=0, padx=pad_s, pady=(0, pad_w), sticky="ew")
        file_frame.columnconfigure(0, weight=1)

        self._file_label = customtkinter.CTkLabel(
            file_frame,
            text="等待文件…",
            font=FONTS["small"],
            text_color=COLORS["text_dim"],
            anchor="w",
        )
        self._file_label.grid(row=0, column=0, sticky="w")

        self._file_pct_label = customtkinter.CTkLabel(
            file_frame,
            text="0%",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="e",
        )
        self._file_pct_label.grid(row=0, column=1, sticky="e")
        row += 1

        self._file_progress = customtkinter.CTkProgressBar(
            self,
            fg_color=COLORS["bg_medium"],
            progress_color=COLORS["accent"],
            corner_radius=6,
            height=14,
        )
        self._file_progress.set(0)
        self._file_progress.grid(
            row=row, column=0, padx=pad_s, pady=(0, pad_w), sticky="ew",
        )
        row += 1

        # --- Overall (batch) ---
        overall_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        overall_frame.grid(row=row, column=0, padx=pad_s, pady=(0, pad_w), sticky="ew")
        overall_frame.columnconfigure(0, weight=1)

        self._overall_label = customtkinter.CTkLabel(
            overall_frame,
            text="总体进度",
            font=FONTS["small"],
            text_color=COLORS["text_dim"],
            anchor="w",
        )
        self._overall_label.grid(row=0, column=0, sticky="w")

        self._overall_count_label = customtkinter.CTkLabel(
            overall_frame,
            text="0/0 文件完成",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="e",
        )
        self._overall_count_label.grid(row=0, column=1, sticky="e")
        row += 1

        self._overall_progress = customtkinter.CTkProgressBar(
            self,
            fg_color=COLORS["bg_medium"],
            progress_color=COLORS["accent"],
            corner_radius=6,
            height=14,
        )
        self._overall_progress.set(0)
        self._overall_progress.grid(
            row=row, column=0, padx=pad_s, pady=(0, pad_w), sticky="ew",
        )
        row += 1

        # --- Status + elapsed time ---
        status_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        status_frame.grid(
            row=row, column=0, padx=pad_s, pady=(0, pad_s), sticky="ew",
        )
        status_frame.columnconfigure(0, weight=1)

        self._status_label = customtkinter.CTkLabel(
            status_frame,
            text="就绪",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        )
        self._status_label.grid(row=0, column=0, sticky="w")

        self._elapsed_label = customtkinter.CTkLabel(
            status_frame,
            text="⏱ 00:00",
            font=FONTS["small"],
            text_color=COLORS["text_dim"],
            anchor="e",
        )
        self._elapsed_label.grid(row=0, column=1, sticky="e")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def update_file_progress(self, percentage: float, filename: str) -> None:
        """Update the current-file progress bar and label.

        Args:
            percentage: Value between 0.0 and 1.0.
            filename: Display name of the file being processed.
        """
        clamped = max(0.0, min(1.0, percentage))
        self._file_progress.set(clamped)
        self._file_pct_label.configure(text=f"{int(clamped * 100)}%")
        self._file_label.configure(text=filename, text_color=COLORS["text_primary"])

    def update_overall_progress(self, current: int, total: int) -> None:
        """Update the overall batch progress bar and count label.

        Args:
            current: Number of files completed so far.
            total: Total number of files to process.
        """
        if total > 0:
            self._overall_progress.set(current / total)
        else:
            self._overall_progress.set(0)
        self._overall_count_label.configure(text=f"{current}/{total} 文件完成")

    def set_status(self, status: str, color: str | None = None) -> None:
        """Update the status text and optionally its color."""
        self._status_label.configure(
            text=status,
            text_color=color or COLORS["text_secondary"],
        )

    def reset(self) -> None:
        """Reset all progress indicators to zero / defaults."""
        self._file_progress.set(0)
        self._file_pct_label.configure(text="0%")
        self._file_label.configure(text="等待文件…", text_color=COLORS["text_dim"])
        self._overall_progress.set(0)
        self._overall_count_label.configure(text="0/0 文件完成")
        self._status_label.configure(text="就绪", text_color=COLORS["text_secondary"])
        self._elapsed_label.configure(text="⏱ 00:00")
        self.stop_timer()

    def start_timer(self) -> None:
        """Start (or restart) the elapsed-time counter."""
        self.stop_timer()
        self._start_time = time.monotonic()
        self._timer_running = True
        self._tick()

    def stop_timer(self) -> None:
        """Stop the elapsed-time counter."""
        self._timer_running = False
        if self._timer_after_id is not None:
            try:
                self.after_cancel(self._timer_after_id)
            except Exception:
                pass
            self._timer_after_id = None

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _tick(self) -> None:
        if not self._timer_running or self._start_time is None:
            return
        elapsed = time.monotonic() - self._start_time
        mins, secs = divmod(int(elapsed), 60)
        hrs, mins = divmod(mins, 60)
        if hrs:
            display = f"⏱ {hrs:02d}:{mins:02d}:{secs:02d}"
        else:
            display = f"⏱ {mins:02d}:{secs:02d}"
        self._elapsed_label.configure(text=display)
        self._timer_after_id = self.after(500, self._tick)

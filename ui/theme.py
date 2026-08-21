"""Theme constants and styling for the VideoResize application.

Dark theme with accent color #4A9EFF. Provides centralized color palette,
font definitions, padding constants, and a theme application function.
"""

from __future__ import annotations

import customtkinter


# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------
COLORS: dict[str, str] = {
    "bg_dark":         "#1a1a2e",
    "bg_medium":       "#16213e",
    "bg_light":        "#0f3460",
    "accent":          "#4A9EFF",
    "accent_hover":    "#3A8EEF",
    "success":         "#00C853",
    "warning":         "#FFB300",
    "error":           "#FF5252",
    "text_primary":    "#FFFFFF",
    "text_secondary":  "#B0BEC5",
    "text_dim":        "#607D8B",
    "border":          "#2A2A4A",
}

# ---------------------------------------------------------------------------
# Font definitions  (Microsoft YaHei UI for CJK, Consolas for mono)
# ---------------------------------------------------------------------------
FONTS: dict[str, tuple[str, int] | tuple[str, int, str]] = {
    "title":   ("Microsoft YaHei UI", 16, "bold"),
    "heading": ("Microsoft YaHei UI", 13, "bold"),
    "body":    ("Microsoft YaHei UI", 11),
    "small":   ("Microsoft YaHei UI", 9),
    "mono":    ("Consolas", 10),
}

# ---------------------------------------------------------------------------
# Padding / spacing helpers
# ---------------------------------------------------------------------------
PADDING: dict[str, int] = {
    "section": 15,
    "widget":  8,
    "inner":   5,
}


def apply_theme(root: customtkinter.CTk) -> None:
    """Apply the global dark theme to the application *root* window."""
    customtkinter.set_appearance_mode("dark")
    customtkinter.set_default_color_theme("blue")

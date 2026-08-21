"""
VideoResize - 便携式 Windows 视频处理工具
Portable Windows Video Processing Tool

基于 FFmpeg 的视频格式转换、压缩、截取工具
Built on FFmpeg for video conversion, compression, and trimming

Author: VideoResize
License: MIT
"""

import sys
import os

# Ensure the application can find its modules when packaged
if getattr(sys, 'frozen', False):
    # Running as compiled exe (PyInstaller)
    APP_DIR = os.path.dirname(sys.executable)
else:
    # Running as script
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

# Add app directory to path
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from app import VideoResizeApp


def main():
    """应用入口 / Application entry point."""
    app = VideoResizeApp()
    app.mainloop()


if __name__ == "__main__":
    main()

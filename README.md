# VideoResize

VideoResize 是一款拥有 iOS 风格极简 UI 的视频处理工具，支持视频压缩、等分切割和片段截取等功能。
底层基于 FFmpeg，利用自定义界面大幅降低了视频处理的学习成本。

## 主要特性

- **极简设计**: 顶级目标直达，核心设置动态聚焦，去除多余视觉干扰。
- **高级设置抽屉**: 对普通用户隐藏复杂参数，同时为高级用户保留（编码、帧率、格式等）。
- **多模式支持**:
  - 视频压缩
  - 等分切割
  - 片段截取
- **批量处理**: 支持一键扫描目录下的视频文件进行批量处理。

## 源码与编译

如果您需要自行编译本项目：

1. 确保安装了 `uv` 和 Python (>=3.10)。
2. 克隆本仓库：
   ```bash
   git clone https://github.com/yong9875/VideoResize.git
   cd VideoResize
   ```
3. 放入 FFmpeg：
   下载 `ffmpeg.exe` 和 `ffprobe.exe`，将其放置在项目根目录下的 `ffmpeg/` 文件夹中。
4. 运行编译脚本：
   ```bash
   uv run python build.py
   ```
5. 编译完成后，您可以在 `dist/VideoResize` 目录下找到最终的可执行文件。

## 许可证

本项目基于 MIT License 协议开源。
版权所有 (c) YD Works

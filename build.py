"""
VideoResize PyInstaller 打包脚本
Build script for creating portable VideoResize distribution

Usage:
    python build.py

This script:
1. Checks for required dependencies
2. Finds the CustomTkinter package location
3. Runs PyInstaller with correct settings
4. Copies FFmpeg binaries to output
5. Creates the final portable distribution folder
"""

import os
import sys
import shutil
import subprocess
import importlib


def get_package_path(package_name: str) -> str:
    """获取 Python 包的安装路径 / Get installed path of a Python package."""
    try:
        mod = importlib.import_module(package_name)
        return os.path.dirname(mod.__file__)
    except ImportError:
        return None


def find_ffmpeg_binaries() -> tuple:
    """
    查找 FFmpeg 二进制文件 / Find FFmpeg binaries.
    Returns (ffmpeg_path, ffprobe_path) or (None, None).
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    ffmpeg_dir = os.path.join(script_dir, "ffmpeg")

    ffmpeg_exe = os.path.join(ffmpeg_dir, "ffmpeg.exe")
    ffprobe_exe = os.path.join(ffmpeg_dir, "ffprobe.exe")

    if os.path.exists(ffmpeg_exe) and os.path.exists(ffprobe_exe):
        return ffmpeg_exe, ffprobe_exe

    # Check if in PATH
    for path_dir in os.environ.get("PATH", "").split(os.pathsep):
        ffmpeg_exe = os.path.join(path_dir, "ffmpeg.exe")
        ffprobe_exe = os.path.join(path_dir, "ffprobe.exe")
        if os.path.exists(ffmpeg_exe) and os.path.exists(ffprobe_exe):
            return ffmpeg_exe, ffprobe_exe

    return None, None


def build():
    """执行打包构建 / Execute the build process."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dist_dir = os.path.join(script_dir, "dist")
    build_dir = os.path.join(script_dir, "build_temp")
    output_dir = os.path.join(dist_dir, "VideoResize")

    print("=" * 60)
    print("  🎬 VideoResize Build Script")
    print("=" * 60)

    # Step 1: Check dependencies
    print("\n📦 Step 1: Checking dependencies...")

    ctk_path = get_package_path("customtkinter")
    if not ctk_path:
        print("❌ CustomTkinter not found. Install with: pip install customtkinter")
        sys.exit(1)
    print(f"  ✅ CustomTkinter found: {ctk_path}")

    try:
        import PyInstaller
        print(f"  ✅ PyInstaller found: {PyInstaller.__version__}")
    except ImportError:
        print("❌ PyInstaller not found. Install with: pip install pyinstaller")
        sys.exit(1)

    # Step 2: Check for FFmpeg
    print("\n🔍 Step 2: Checking for FFmpeg...")
    ffmpeg_path, ffprobe_path = find_ffmpeg_binaries()
    if ffmpeg_path:
        print(f"  ✅ FFmpeg found: {ffmpeg_path}")
        print(f"  ✅ FFprobe found: {ffprobe_path}")
    else:
        print("  ⚠️  FFmpeg not found. The build will proceed, but you'll need to")
        print("     add ffmpeg.exe and ffprobe.exe to the output ffmpeg/ directory.")

    # Step 3: Clean previous build
    print("\n🧹 Step 3: Cleaning previous builds...")
    for d in [build_dir, output_dir]:
        if os.path.exists(d):
            shutil.rmtree(d)
            print(f"  Removed: {d}")

    # Step 4: Run PyInstaller
    print("\n🔨 Step 4: Running PyInstaller...")
    main_script = os.path.join(script_dir, "main.py")

    pyinstaller_args = [
        sys.executable, "-m", "PyInstaller",
        "--onedir",
        "--windowed",
        "--name", "VideoResize",
        f"--add-data={ctk_path};customtkinter/",
        "--distpath", dist_dir,
        "--workpath", build_dir,
        "--noconfirm",
        "--clean",
    ]

    # Add icon if available
    icon_path = os.path.join(script_dir, "assets", "icon.ico")
    if os.path.exists(icon_path):
        pyinstaller_args.append(f"--icon={icon_path}")
        print(f"  Using icon: {icon_path}")

    pyinstaller_args.append(main_script)

    print(f"  Command: {' '.join(pyinstaller_args)}")
    result = subprocess.run(pyinstaller_args, cwd=script_dir)

    if result.returncode != 0:
        print("❌ PyInstaller build failed!")
        sys.exit(1)

    print("  ✅ PyInstaller build successful!")

    # Step 5: Copy FFmpeg binaries
    print("\n📋 Step 5: Setting up FFmpeg...")
    ffmpeg_output_dir = os.path.join(output_dir, "ffmpeg")
    os.makedirs(ffmpeg_output_dir, exist_ok=True)

    if ffmpeg_path:
        shutil.copy2(ffmpeg_path, ffmpeg_output_dir)
        shutil.copy2(ffprobe_path, ffmpeg_output_dir)
        print(f"  ✅ FFmpeg copied to: {ffmpeg_output_dir}")
    else:
        print(f"  ⚠️  Please manually copy ffmpeg.exe and ffprobe.exe to:")
        print(f"     {ffmpeg_output_dir}")

    # Step 6: Create README in output
    print("\n📝 Step 6: Creating README...")
    readme_content = """VideoResize - 便携式视频处理工具
================================

使用说明 / Usage:
1. 确保 ffmpeg/ 目录中有 ffmpeg.exe 和 ffprobe.exe
2. 双击 VideoResize.exe 启动程序
3. 选择输入文件或文件夹
4. 设置输出格式、编码、质量等参数
5. 点击"开始处理"

FFmpeg 下载:
- https://www.gyan.dev/ffmpeg/builds/
- https://github.com/BtbN/FFmpeg-Builds/releases

注意: 选择 "release essentials" 版本，解压后将 bin/ 目录中的
ffmpeg.exe 和 ffprobe.exe 复制到本程序的 ffmpeg/ 目录即可。
"""
    readme_path = os.path.join(output_dir, "README.txt")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(readme_content)
    print(f"  ✅ README created: {readme_path}")

    # Step 7: Clean up
    print("\n🧹 Step 7: Cleaning up...")
    if os.path.exists(build_dir):
        shutil.rmtree(build_dir)
    spec_file = os.path.join(script_dir, "VideoResize.spec")
    if os.path.exists(spec_file):
        os.remove(spec_file)

    # Done
    print("\n" + "=" * 60)
    print("  ✅ Build complete!")
    print(f"  📂 Output: {output_dir}")
    print("=" * 60)

    if not ffmpeg_path:
        print("\n⚠️  IMPORTANT: Don't forget to add FFmpeg binaries!")
        print(f"   Copy ffmpeg.exe and ffprobe.exe to: {ffmpeg_output_dir}")


if __name__ == "__main__":
    build()

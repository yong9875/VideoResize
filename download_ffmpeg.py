import urllib.request
import sys
import zipfile
import os
import shutil

url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
file_name = "ffmpeg.zip"

print(f"Downloading {url}...")
urllib.request.urlretrieve(url, file_name)
print("Download complete.")

print("Extracting...")
with zipfile.ZipFile(file_name, 'r') as zip_ref:
    zip_ref.extractall("ffmpeg_temp")
print("Extraction complete.")

# Move binaries
print("Moving binaries...")
ffmpeg_exe = r"ffmpeg_temp\ffmpeg-master-latest-win64-gpl\bin\ffmpeg.exe"
ffprobe_exe = r"ffmpeg_temp\ffmpeg-master-latest-win64-gpl\bin\ffprobe.exe"
dest_dir = r"ffmpeg"
os.makedirs(dest_dir, exist_ok=True)
shutil.copy2(ffmpeg_exe, dest_dir)
shutil.copy2(ffprobe_exe, dest_dir)

print("Binaries moved successfully.")

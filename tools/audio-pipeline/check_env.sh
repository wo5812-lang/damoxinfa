#!/usr/bin/env bash
# 环境自检：告诉用户哪条路径可用、缺什么、怎么装。用法：bash scripts/check_env.sh
ok(){ printf "  ✅ %-14s %s\n" "$1" "$2"; }
no(){ printf "  ❌ %-14s %s\n" "$1" "$2"; }
has(){ command -v "$1" >/dev/null 2>&1; }
echo "== 采集 =="
has yt-dlp && ok yt-dlp "$(yt-dlp --version)" || no yt-dlp "pip install -U yt-dlp  （B站/YouTube 主力；抖音常需降级）"
has curl && ok curl "" || no curl "系统自带，缺失请安装"
python3 -c "import requests" 2>/dev/null && ok requests "" || no requests "pip install requests"
echo "== 媒体 =="
has ffmpeg && ok ffmpeg "" || no ffmpeg "brew install ffmpeg / apt install ffmpeg"
has ffprobe && ok ffprobe "" || no ffprobe "随 ffmpeg 安装"
echo "== 转写（任一可用即可）=="
T=0
has whisper-cli && { ok whisper-cli "whisper.cpp"; T=1; } || no whisper-cli "brew install whisper-cpp，并下载 ggml-small.bin"
python3 -c "import mlx_whisper" 2>/dev/null && { ok mlx-whisper "Apple 芯片"; T=1; } || no mlx-whisper "pip install mlx-whisper（仅 Apple 芯片）"
python3 -c "import faster_whisper" 2>/dev/null && { ok faster-whisper ""; T=1; } || no faster-whisper "pip install faster-whisper"
echo "== 提炼（任一可用即可）=="
has ollama && ollama list 2>/dev/null | sed -n '2,4p' | sed 's/^/     /' && ok ollama "本地模型" || no ollama "可选；没有时由当前对话的大模型直接提炼"
echo "== 磁盘 =="
df -h . | tail -1 | awk '{print "  可用空间 "$4"（建议 ≥ 10G；不足时pipeline.py 加 --delete-media）"}'
echo
if [ "$T" = 0 ]; then echo "⚠️ 无本地转写工具：只能处理平台已有字幕、用户提供的 SRT/TXT，或请用户安装上面任一转写工具。"; fi
echo "降级路线：平台字幕 → yt-dlp 下载音轨 → 公开解析服务 → 请用户把视频/字幕放进 inbox/ 目录。"

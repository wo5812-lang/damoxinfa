#!/usr/bin/env bash
# 视觉蒸馏环境自检。用法：bash scripts/check_env.sh
ok(){ printf "  ✅ %-16s %s\n" "$1" "$2"; }
no(){ printf "  ❌ %-16s %s\n" "$1" "$2"; }
has(){ command -v "$1" >/dev/null 2>&1; }

echo "== 视频采集 =="
has yt-dlp && ok yt-dlp "$(yt-dlp --version)" || no yt-dlp "pip install -U yt-dlp（B站/YouTube可用；抖音/小红书常需手动放 inbox/）"

echo "== 抽帧与拼图 =="
has ffmpeg  && ok ffmpeg  "" || no ffmpeg  "brew install ffmpeg / apt install ffmpeg（视频抽帧必需）"
has ffprobe && ok ffprobe "" || no ffprobe "随 ffmpeg 安装"
python3 -c "import PIL" 2>/dev/null && ok "Pillow (PIL)" "" || no "Pillow (PIL)" "pip install pillow（用于去重和拼联系表）"

echo "== 视觉理解（二选一即可）=="
if has ollama; then
  vlm=$(ollama list 2>/dev/null | grep -Ei 'vl|vision|llava|minicpm-v|qwen2\.5vl|qwen3-vl|gemma3' || true)
  if [ -n "$vlm" ]; then
    ok "Ollama 视觉模型" "已安装："
    echo "$vlm" | sed 's/^/     /'
  else
    no "Ollama 视觉模型" "可选：ollama pull qwen2.5vl:7b（不装也可以直接把联系表发给当前多模态大模型）"
  fi
else
  no "Ollama 视觉模型" "可选；不装也能直接把生成的 contact.jpg 联系表交给当前对话的多模态大模型"
fi

echo "== 磁盘 =="
df -h . | tail -1 | awk '{print "  可用空间 "$4"（视觉任务需下载原视频，建议 ≥ 10G；抽完帧可加 --delete-video 删除原片）"}'
echo
echo "降级路线：yt-dlp 下载原视频 → 用户把视频放入 inbox/<ID>.mp4 → 用户把图文/截图放入 inbox/<ID>/ 目录。"

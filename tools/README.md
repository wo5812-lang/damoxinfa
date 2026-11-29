# 通用蒸馏工具链（本地研究使用）

当你用本仓库的 `references/distill-method.md` 拆另一位行业前辈时，可用这里的脚本完成本地素材处理。**所有下载的视频、音轨、字幕、关键帧和台账都只放在 `_private/`，不要提交到公开仓库。**

## 1. 口播 / 访谈 / 课程类（`audio-pipeline/`）

适用于靠说话传递观点和判断的内容：
- `check_env.sh`：检查 yt-dlp、ffmpeg、whisper/mlx-whisper、Ollama 和磁盘空间
- `pipeline.py`：按台账断点续跑（`fetch` 取字幕或音轨 → `transcribe` 转写 → `cards` 本地提炼），支持 `--delete-media` 省空间，也支持把本地视频/字幕放入 `inbox/` 兜底
- `check_catalog.py`：校验台账去重、状态和主题平衡

## 2. 穿搭 / 美妆 / AIGC 画面类（`visual-pipeline/`）

适用于核心信息在画面里的内容：
- `check_env.sh`：检查 yt-dlp、ffmpeg、Pillow、Ollama 视觉模型和磁盘空间
- `fetch_video.py`：断点续跑下载原视频（720p），或直接读取 `inbox/<ID>.mp4` 和图文/截图目录 `inbox/<ID>/`
- `frames.py`：场景切换 + 定时兜底抽关键帧、感知哈希去重、拼带时间码的联系表（`contact.jpg`），支持视频与图片集，可选 `--vlm` 调本地视觉模型
- `outfit-rubric.md` / `aigc-rubric.md`：穿搭拆解与 AIGC 提示词反推的字段规范
- `check_visual_ledger.py`：校验视觉台账去重与阶段覆盖率

#!/usr/bin/env python3
"""泄露检查：确认一个 Skill 目录里没有原始语料，可以公开分享。
用法：python3 scripts/check_clean.py <skill目录> [--max-quote 20]
检查项：
  - 媒体 / 字幕 / 原始数据文件（.mp4 .mov .mp3 .wav .m4a .jpg .png .webp .srt .vtt .ass .json 语料等）
  - 链接（http/https），许可证官网除外
  - 时间码（如 01:23、1:02:03）
  - 平台作品 ID（B 站 BV 号、16～19 位数字 ID）
  - 长引语：中文引号或直角引号内超过 N 个字的句子
  - 指向原始出处的字样（原话、逐字、转写、字幕节选、原片）
跳过：_private/ 目录、.git/、LICENSE 文件、本脚本自身。"""
import argparse, re, sys
from pathlib import Path

MEDIA = {".mp4", ".mov", ".webm", ".mkv", ".mp3", ".wav", ".m4a", ".aac", ".flac",
         ".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".srt", ".vtt", ".ass", ".lrc"}
TEXT = {".md", ".txt", ".csv", ".json", ".py", ".sh", ".tpl", ".yaml", ".yml", ".html", ".opml"}
ALLOW_URL = ("creativecommons.org", "opensource.org", "spdx.org", "127.0.0.1", "localhost", "wo5812-lang/damoxinfa", "wo5812-lang.github.io/damoxinfa")
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("root"); ap.add_argument("--max-quote", type=int, default=20)
a = ap.parse_args()
root = Path(a.root).resolve()
me = Path(__file__).resolve()

rules = [
    ("链接", re.compile(r"https?://[^\s)\]>\"']+")),
    ("时间码", re.compile(r"(?<![\d.])(?:\d{1,2}:)?[0-5]?\d:[0-5]\d(?![\d])")),
    ("作品ID", re.compile(r"\bBV[0-9A-Za-z]{10}\b|(?<!\d)\d{16,19}(?!\d)")),
    ("长引语", re.compile(r"[“「『]([^”」』\n]{%d,})[”」』]" % (a.max_quote + 1))),
    ("出处字样", re.compile(r"原话|逐字|转写稿|字幕节选|原片\s*\d|片中说")),
]
issues = []
for p in sorted(root.rglob("*")):
    rel = p.relative_to(root)
    if any(part in ("_private", ".git", "__pycache__") for part in rel.parts) or p.resolve() == me:
        continue
    if p.is_dir():
        continue
    if p.name.upper().startswith("LICENSE") or p.name in (".gitignore", ".DS_Store"):
        continue
    ext = p.suffix.lower()
    if ext in MEDIA:
        issues.append(f"{rel}: 媒体/字幕/原始数据文件不应进入分享包"); continue
    if ext not in TEXT:
        continue
    for ln, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        for name, rx in rules:
            for m in rx.finditer(line):
                hit = m.group(0)
                if name == "链接" and any(d in hit for d in ALLOW_URL):
                    continue
                if name == "出处字样" and ("不含" in line or "不包含" in line or "不出现" in line or "不要" in line or "不搬运" in line or "检查" in line or "只留" in line or "_private" in line):
                    continue
                issues.append(f"{rel}:{ln}: {name} → {hit[:60]}")
if issues:
    print("❌ 发现可能的原始语料，请移到 _private/ 或改写后再分享：")
    for i in issues[:200]: print("  " + i)
    if len(issues) > 200: print(f"  ……另有 {len(issues) - 200} 处")
    sys.exit(1)
print(f"✅ {root.name}：未发现链接、时间码、作品 ID、长引语或媒体文件，可以分享。")

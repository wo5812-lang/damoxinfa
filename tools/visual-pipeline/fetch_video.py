#!/usr/bin/env python3
"""按视觉台账下载原视频，或读取 inbox/ 中的本地视频与图片集（支持断点续跑）。
用法：
  python3 scripts/fetch_video.py ledger.csv --work work [--limit 10]
优先查找：
  1) inbox/<id>/ 目录（图文/截图集）
  2) inbox/<id>.(mp4|mov|webm|mkv|jpg|png|webp)
  3) yt-dlp 下载最高 720p 原视频（控制体积且足够看清穿搭与构图）"""
import argparse, csv, shutil, subprocess
from collections import Counter
from pathlib import Path

COLS = ["platform", "id", "url", "title", "mode", "stage", "media", "frames_dir", "note"]
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")
IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")

def load(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for c in COLS: r.setdefault(c, "")
        r["stage"] = r["stage"] or "登记"
    return rows

def save(p, rows):
    keys = COLS + [k for k in rows[0] if k not in COLS]
    tmp = Path(str(p) + ".tmp")
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    tmp.replace(p)

def fetch_one(r, work, inbox):
    vid = r["id"]
    img_dir = inbox / vid
    if img_dir.is_dir() and any(f.suffix.lower() in IMG_EXTS for f in img_dir.iterdir()):
        r["media"] = str(img_dir)
        return "已取视频", "用户提供图片集"
    for ext in VIDEO_EXTS + IMG_EXTS:
        f = inbox / f"{vid}{ext}"
        if f.exists():
            r["media"] = str(f)
            return "已取视频", "用户提供本地素材"
    if not shutil.which("yt-dlp"):
        return "待用户提供", f"无 yt-dlp；请放视频到 inbox/{vid}.mp4 或截图到 inbox/{vid}/"
    out_tpl = str(work / f"{vid}.%(ext)s")
    cmd = ["yt-dlp", "-f", "bv*[height<=720]+ba/b[height<=720]/b", "--merge-output-format", "mp4", "-o", out_tpl, r["url"]]
    res = subprocess.run(cmd, capture_output=True, text=True)
    found = [f for ext in VIDEO_EXTS for f in work.glob(f"{vid}{ext}")]
    if found:
        r["media"] = str(found[0])
        return "已取视频", "yt-dlp 原视频"
    err = (res.stderr or "").lower()
    if any(k in err for k in ("404", "not found", "unavailable")):
        return "失效", "平台返回作品不存在"
    if any(k in err for k in ("403", "login", "cookies", "private")):
        return "待用户提供", f"需登录或被拒（抖音/小红书常见）；请放入 inbox/{vid}.mp4 或 inbox/{vid}/"
    tail = (res.stderr or "").strip().splitlines()[-1][:120] if res.stderr else "下载失败"
    return "待用户提供", f"下载失败：{tail}"

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("ledger")
ap.add_argument("--work", default="work")
ap.add_argument("--limit", type=int, default=0)
a = ap.parse_args()

L = Path(a.ledger)
work = Path(a.work); work.mkdir(parents=True, exist_ok=True)
inbox = L.parent / "inbox"; inbox.mkdir(parents=True, exist_ok=True)
rows = load(L)
todo = [r for r in rows if r["stage"] in ("登记", "待用户提供")]
if a.limit: todo = todo[: a.limit]
print(f"fetch_video: 待处理 {len(todo)} 条（已完成的自动跳过）")
for n, r in enumerate(todo, 1):
    st, note = fetch_one(r, work, inbox)
    r["stage"], r["note"] = st, note
    save(L, rows)
    print(f"[{n}/{len(todo)}] {r['id']} → {st}（{note}）")
print("阶段分布：", dict(Counter(r["stage"] for r in rows)))

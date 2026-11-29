#!/usr/bin/env python3
"""按台账逐条推进：取素材 → 转写，支持断点续跑与降级。
用法：
  python3 scripts/pipeline.py ledger.csv --stage fetch      # 取字幕或音轨
  python3 scripts/pipeline.py ledger.csv --stage transcribe # 转写音轨为 SRT
  python3 scripts/pipeline.py ledger.csv --stage cards --model qwen3.5:4b  # 本地 Ollama 提炼卡片（可选）
台账 UTF-8 CSV，至少含 platform,id,url,stage 列；脚本会自动补列。stage 取值：
  登记 → 已取素材 → 已转写 → 已提炼 → 已复核；另有 失效 / 受限 / 待用户提供。
同目录 inbox/ 中若有 <id>.mp4/.m4a/.mp3/.wav/.srt/.txt，会优先使用（用户手动提供的素材）。"""
import argparse, csv, json, shutil, subprocess, sys, urllib.request
from pathlib import Path

STAGES = ["登记", "已取素材", "已转写", "已提炼", "已复核"]
COLS = ["platform", "id", "url", "title", "stage", "topic", "dup_of", "media", "srt", "note"]
PROMPT = ("仅根据下面带时间码的连续字幕，用中文输出 JSON 数组，每个议题一项："
          '{"ts":"起始时间","asker":"提问者处境（自述）","answer":"讲者回答","reason":"理由与条件","reverse":"什么条件会改变结论","type":"判断|背景|推广|只提问"}。'
          "区分自述与核实事实；没有回答写 type=只提问；不要从标题补写结论。\n\n")

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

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

def fetch(r, work, inbox):
    for ext in (".srt", ".vtt", ".txt"):
        f = inbox / f"{r['id']}{ext}"
        if f.exists(): r["srt"] = str(f); return "已转写", "用户提供字幕"
    for ext in (".mp4", ".m4a", ".mp3", ".wav", ".webm"):
        f = inbox / f"{r['id']}{ext}"
        if f.exists(): r["media"] = str(f); return "已取素材", "用户提供媒体"
    if not shutil.which("yt-dlp"):
        return "待用户提供", "无 yt-dlp；请把视频或字幕放进 inbox/" + r["id"] + ".*"
    out = work / r["id"]
    # 1) 平台字幕
    run(["yt-dlp", "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", "zh.*,ai-zh", "--convert-subs", "srt", "-o", str(out), r["url"]])
    subs = sorted(work.glob(r["id"] + "*.srt"))
    if subs: r["srt"] = str(subs[0]); return "已转写", "平台字幕"
    # 2) 只下音轨
    res = run(["yt-dlp", "-f", "ba/b", "-x", "--audio-format", "m4a", "-o", str(out) + ".%(ext)s", r["url"]])
    m = sorted(work.glob(r["id"] + ".m4a"))
    if m: r["media"] = str(m[0]); return "已取素材", "yt-dlp 音轨"
    err = (res.stderr or "").lower()
    if "404" in err or "not found" in err or "unavailable" in err: return "失效", "平台返回不存在"
    if "login" in err or "cookies" in err or "403" in err or "private" in err:
        return "待用户提供", "需登录或被拒（抖音常见）；可用公开解析服务，或请用户放入 inbox/"
    return "待用户提供", "下载失败：" + (res.stderr or "").strip().splitlines()[-1][:120] if res.stderr else "下载失败"

def transcribe(r, work):
    media = Path(r["media"]); wav = work / f"{r['id']}.wav"; base = work / r["id"]
    if run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(media), "-vn", "-ar", "16000", "-ac", "1", str(wav)]).returncode:
        return "待用户提供", "音轨不可读"
    ok = False
    mp = r.get("_model") or ""
    if shutil.which("whisper-cli") and mp:
        ok = run(["whisper-cli", "-m", mp, "-l", "zh", "-f", str(wav), "-osrt", "-of", str(base)]).returncode == 0
    if not ok:
        code = ("import sys\n"
                "try:\n import mlx_whisper as m; r=m.transcribe(sys.argv[1],language='zh'); segs=r['segments']\n"
                "except ImportError:\n from faster_whisper import WhisperModel as W; s,_=W('small').transcribe(sys.argv[1],language='zh'); segs=[{'start':x.start,'end':x.end,'text':x.text} for x in s]\n"
                "f=lambda t:'%02d:%02d:%02d,%03d'%(t//3600,t%3600//60,t%60,(t%1)*1000)\n"
                "open(sys.argv[2],'w').write(''.join(f\"{i}\\n{f(x['start'])} --> {f(x['end'])}\\n{x['text'].strip()}\\n\\n\" for i,x in enumerate(segs,1)))\n")
        res = run([sys.executable, "-c", code, str(wav), str(base) + ".srt"])
        if res.returncode: return "待用户提供", "无可用转写工具，先运行 check_env.sh"
    wav.unlink(missing_ok=True)
    r["srt"] = str(base) + ".srt"
    return "已转写", "本地转写"

def cards(r, work, model):
    srt = Path(r["srt"]).read_text(encoding="utf-8", errors="ignore")[:24000]
    body = json.dumps({"model": model, "prompt": PROMPT + srt, "stream": False, "format": "json"}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", body, {"Content-Type": "application/json"})
    out = json.loads(urllib.request.urlopen(req, timeout=600).read())["response"]
    (work / f"{r['id']}.cards.json").write_text(out, encoding="utf-8")
    return "已提炼", "本地模型卡片，待人工复核"

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("ledger"); ap.add_argument("--stage", choices=["fetch", "transcribe", "cards"], required=True)
ap.add_argument("--work", default="work"); ap.add_argument("--whisper-model", default="")
ap.add_argument("--model", default="qwen3.5:4b"); ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--delete-media", action="store_true", help="转写成功后删除媒体，节省磁盘")
a = ap.parse_args()
L = Path(a.ledger); work = Path(a.work); work.mkdir(exist_ok=True); inbox = L.parent / "inbox"; inbox.mkdir(exist_ok=True)
rows = load(L)
need = {"fetch": ["登记", "待用户提供"], "transcribe": ["已取素材"], "cards": ["已转写"]}[a.stage]
todo = [r for r in rows if r["stage"] in need and not r["dup_of"]]
if a.limit: todo = todo[: a.limit]
print(f"{a.stage}: 待处理 {len(todo)} 条（已完成的会跳过）")
for n, r in enumerate(todo, 1):
    r["_model"] = a.whisper_model
    try:
        st, note = {"fetch": lambda: fetch(r, work, inbox), "transcribe": lambda: transcribe(r, work), "cards": lambda: cards(r, work, a.model)}[a.stage]()
    except Exception as e:
        st, note = r["stage"], f"异常：{e}"[:150]
    r.pop("_model", None)
    if st == "已转写" and a.delete_media and r["media"] and "inbox" not in r["media"]:
        Path(r["media"]).unlink(missing_ok=True); r["media"] = ""
    r["stage"], r["note"] = st, note
    save(L, rows)  # 每条落盘，断了重跑即续
    print(f"[{n}/{len(todo)}] {r['id']} → {st}（{note}）")
from collections import Counter
print("阶段分布：", dict(Counter(r["stage"] for r in rows)))

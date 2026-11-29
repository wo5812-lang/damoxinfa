#!/usr/bin/env python3
"""视觉通道：从视频或图片集抽关键帧、感知哈希去重、拼带时间码的联系表，可选调用 Ollama 视觉模型出结构化 JSON。
用法：
  python3 scripts/frames.py video.mp4 --id 7xxxx --mode outfit
  python3 scripts/frames.py inbox/7xxxx/ --id 7xxxx --mode aigc
  python3 scripts/frames.py video.mp4 --id 7xxxx --mode aigc --vlm qwen2.5vl:7b
  python3 scripts/frames.py --ledger ledger.csv --mode outfit [--delete-video]"""
import argparse, base64, csv, json, re, shutil, subprocess, sys, urllib.request
from pathlib import Path

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
PROMPTS = {
 "outfit": "你是穿搭研究助理。只根据画面，输出 JSON："
   '{"scene":"场景与光线","items":[{"part":"上装|下装|外套|鞋|包|配饰","item":"品类","color":"颜色","material":"材质推测","fit":"版型与长度"}],'
   '"palette":["主色","辅色","点缀色"],"layering":"比例与叠穿手法","style":"风格标签","key_trick":"这套最值得学的一招","uncertain":"看不清或推测的部分"}。'
   "不评价身材，不编造品牌。",
 "aigc": "你是 AIGC 视觉研究助理，任务是反推可复现该画面的提示词。只根据画面，输出 JSON："
   '{"subject":"主体","setting":"环境背景","composition":"构图与景别","camera":"机位/焦段/景深","lighting":"光线方向与质感","color_grade":"色调与调色",'
   '"style":"媒介与风格","texture":"材质细节","motion":"镜头与主体运动（静态图留空）","artifacts":"生成痕迹",'
   '"prompt_en":"英文正向提示词，逗号分隔，按 主体→环境→构图镜头→光线调色→风格材质→画质 排序","negative":"建议负向提示词","model_guess":"可能工具（标明推测）","uncertain":"不确定部分"}。',
 "general": "描述画面中支撑讲者观点的视觉信息（文字、图表、演示、镜头语言），输出 JSON："
   '{"onscreen_text":"画面文字","visual_evidence":"关键视觉信息","shot_style":"镜头与画面特点","uncertain":"推测部分"}。',
}

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def duration(v):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)])
    try: return float(r.stdout.strip())
    except ValueError: return 0.0

def ahash(p):
    from PIL import Image
    px = list(Image.open(p).convert("L").resize((16, 16)).tobytes())
    m = sum(px) / len(px)
    return sum(1 << i for i, v in enumerate(px) if v > m)

def dedupe(frames, maxn):
    try:
        keep, last = [], None
        for label, f in frames:
            h = ahash(f)
            if last is not None and bin(h ^ last).count("1") < 18:
                f.unlink(); continue
            keep.append((label, f)); last = h
    except ImportError:
        keep = frames
    if len(keep) > maxn:
        step = len(keep) / maxn
        idx = {int(i * step) for i in range(maxn)}
        for i, (_, f) in enumerate(keep):
            if i not in idx: f.unlink()
        keep = [k for i, k in enumerate(keep) if i in idx]
    return keep

def extract_video(video, vid, d, scene, every, maxn, width):
    if not shutil.which("ffmpeg"): sys.exit("缺少 ffmpeg，先运行 bash scripts/check_env.sh")
    for f in d.glob("raw_*.jpg"): f.unlink()
    vf = f"select='eq(n,0)+gt(scene,{scene})+gte(t-prev_selected_t,{every})',scale={width}:-2,showinfo"
    r = run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", vf, "-fps_mode", "vfr", "-q:v", "3", str(d / "raw_%04d.jpg")])
    if r.returncode != 0:
        r = run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", vf, "-vsync", "vfr", "-q:v", "3", str(d / "raw_%04d.jpg")])
    ts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    raws = sorted(d.glob("raw_*.jpg"))
    frames = []
    for f, t in zip(raws, ts):
        nf = d / f"{vid}_t{t:06.1f}.jpg"; f.rename(nf)
        frames.append((f"{int(t // 60):02d}:{t % 60:04.1f}", nf))
    for f in d.glob("raw_*.jpg"): f.unlink()
    return dedupe(frames, maxn), f"视频 {duration(video):.0f}s"

def extract_images(src, vid, d, maxn, width):
    files = [src] if src.is_file() else sorted(f for f in src.iterdir() if f.suffix.lower() in IMG_EXTS)
    frames = []
    try:
        from PIL import Image
        for i, f in enumerate(files, 1):
            im = Image.open(f).convert("RGB")
            if im.width > width:
                im = im.resize((width, int(im.height * width / im.width)))
            nf = d / f"{vid}_p{i:02d}.jpg"; im.save(nf, quality=88)
            frames.append((f"P{i:02d}", nf))
    except ImportError:
        for i, f in enumerate(files, 1):
            nf = d / f"{vid}_p{i:02d}{f.suffix.lower()}"; shutil.copy2(f, nf)
            frames.append((f"P{i:02d}", nf))
    return dedupe(frames, maxn), f"图片集 {len(files)} 张"

def make_sheet(frames, d, vid, cols=4):
    if not frames: return None
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    ims = [Image.open(f) for _, f in frames]
    w = 360; ims = [im.resize((w, max(1, int(im.height * w / im.width)))) for im in ims]
    h = max(im.height for im in ims); rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * w, rows * (h + 26)), "#ffffff"); D = ImageDraw.Draw(S)
    for i, ((label, _), im) in enumerate(zip(frames, ims)):
        x, y = i % cols * w, i // cols * (h + 26)
        S.paste(im, (x, y + 26)); D.text((x + 8, y + 6), label, fill="#111111")
    p = d / f"{vid}_contact.jpg"; S.save(p, quality=85); return p

def describe(frames, model, mode):
    cards = []
    for label, f in frames:
        body = json.dumps({
            "model": model, "prompt": PROMPTS[mode], "stream": False, "format": "json",
            "images": [base64.b64encode(f.read_bytes()).decode()],
        }).encode()
        req = urllib.request.Request("http://127.0.0.1:11434/api/generate", body, {"Content-Type": "application/json"})
        try:
            out = json.loads(json.loads(urllib.request.urlopen(req, timeout=300).read())["response"])
        except Exception as e:
            out = {"error": str(e)[:120]}
        cards.append({"loc": label, "frame": f.name, **out})
        print(f"  {label} 已拆解")
    return cards

def process_one(src, vid, mode, a):
    d = Path(a.out) / vid; d.mkdir(parents=True, exist_ok=True)
    if src.is_dir() or src.suffix.lower() in IMG_EXTS:
        frames, kind = extract_images(src, vid, d, a.max, a.width)
    else:
        frames, kind = extract_video(src, vid, d, a.scene, a.every, a.max, a.width)
    cs = make_sheet(frames, d, vid)
    meta = {"id": vid, "mode": mode, "source": kind,
            "frames": [{"loc": lb, "file": f.name} for lb, f in frames],
            "contact_sheet": cs.name if cs else ""}
    if a.vlm:
        meta["cards"] = describe(frames, a.vlm, mode)
    (d / f"{vid}_visual.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{vid}（{kind}）→ 保留 {len(frames)} 帧" + (f"，联系表 {cs}" if cs else ""))
    return str(d), ("已拆解" if a.vlm else "已抽帧"), f"{kind}，{len(frames)}帧"

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("source", nargs="?", help="视频文件、单张图片或图片目录")
ap.add_argument("--id"); ap.add_argument("--ledger")
ap.add_argument("--mode", choices=list(PROMPTS), default="outfit")
ap.add_argument("--out", default="work/frames")
ap.add_argument("--vlm", default="", help="Ollama 视觉模型名，如 qwen2.5vl:7b")
ap.add_argument("--scene", type=float, default=0.3, help="场景切换阈值（换装卡点可设 0.2）")
ap.add_argument("--every", type=float, default=4.0, help="无切换时每隔多少秒补一帧")
ap.add_argument("--max", type=int, default=24)
ap.add_argument("--width", type=int, default=768)
ap.add_argument("--delete-video", action="store_true", help="抽帧成功后删除 work/ 下的原视频（不删 inbox/）")
a = ap.parse_args()

if a.ledger:
    L = Path(a.ledger)
    with open(L, encoding="utf-8-sig", newline="") as f: rows = list(csv.DictReader(f))
    for r in rows:
        if r.get("stage") == "已取视频" and r.get("media") and Path(r["media"]).exists():
            m = r.get("mode") if r.get("mode") in PROMPTS else a.mode
            fdir, st, note = process_one(Path(r["media"]), r["id"], m, a)
            r["frames_dir"], r["stage"], r["note"] = fdir, st, note
            if a.delete_video and Path(r["media"]).is_file() and "inbox" not in Path(r["media"]).parts:
                Path(r["media"]).unlink(missing_ok=True); r["media"] = ""
            with open(L, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
elif a.source:
    p = Path(a.source)
    process_one(p, a.id or p.stem, a.mode, a)
else:
    ap.print_help()

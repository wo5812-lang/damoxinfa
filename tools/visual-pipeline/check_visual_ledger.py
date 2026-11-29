"""校验视觉蒸馏台账：ID/链接去重、模式合法性、阶段覆盖率。
用法：python3 scripts/check_visual_ledger.py ledger.csv"""
import argparse, csv
from collections import Counter
from urllib.parse import urlsplit

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("csv_file")
a = ap.parse_args()

need = ["platform", "id", "url", "mode", "stage"]
valid_modes = {"outfit", "aigc", "general"}
valid_stages = {"登记", "已取视频", "已抽帧", "已拆解", "已归纳", "已复核", "失效", "受限", "待用户提供"}
seen, urls, stages, modes, errors = {}, {}, Counter(), Counter(), []

with open(a.csv_file, encoding="utf-8-sig", newline="") as f:
    rd = csv.DictReader(f)
    miss = set(need) - set(rd.fieldnames or [])
    if miss: ap.error("缺少列：" + ", ".join(sorted(miss)))
    for ln, row in enumerate(rd, 2):
        g = lambda k: (row.get(k) or "").strip()
        key = (g("platform"), g("id"))
        if not all(key): errors.append(f"第 {ln} 行：platform 或 id 为空")
        elif key in seen: errors.append(f"第 {ln} 行：作品 ID 与第 {seen[key]} 行重复")
        if g("url"):
            if g("url") in urls: errors.append(f"第 {ln} 行：链接与第 {urls[g('url')]} 行重复")
            u = urlsplit(g("url"))
            if u.scheme not in {"http", "https"} or not u.netloc: errors.append(f"第 {ln} 行：原链接无效")
            urls.setdefault(g("url"), ln)
        if g("mode") not in valid_modes: errors.append(f"第 {ln} 行：mode 非法“{g('mode')}”，应为 outfit/aigc/general")
        if g("stage") not in valid_stages: errors.append(f"第 {ln} 行：stage 非法“{g('stage')}”")
        seen.setdefault(key, ln)
        stages[g("stage")] += 1; modes[g("mode")] += 1

print("模式：", dict(modes))
print("阶段：", dict(stages))
if errors: raise SystemExit("\n".join(errors))
print("✅ 视觉台账检查通过")

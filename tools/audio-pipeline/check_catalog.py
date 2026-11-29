"""校验作品台账：结构、去重、阶段、证据位置与主题平衡。
用法：python3 scripts/check_catalog.py 作品台账.csv [--min-topic 15]
必需列：platform,id,url,status,summary,location；可选列：topic,stage,dup_of。
status ∈ 有正文 / 失效 / 受限 / 待核。"""
import argparse, csv, re
from collections import Counter
from urllib.parse import urlsplit

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("csv_file"); ap.add_argument("--min-topic", type=int, default=15, help="主题作品少于此数时警告")
a = ap.parse_args()
need = ["platform", "id", "url", "status", "summary", "location"]
seen, urls, counts, topics, stages, errors, warns = {}, {}, Counter(), Counter(), Counter(), [], []
TS = re.compile(r"(\d{1,2}:)?\d{1,2}:\d{2}")
with open(a.csv_file, encoding="utf-8-sig", newline="") as f:
    rd = csv.DictReader(f)
    miss = set(need) - set(rd.fieldnames or [])
    if miss: ap.error("缺少列：" + ", ".join(sorted(miss)))
    for ln, row in enumerate(rd, 2):
        g = lambda k: (row.get(k) or "").strip()
        key = (g("platform"), g("id"))
        if not all(key): errors.append(f"第 {ln} 行：platform 或 id 为空")
        elif key in seen: errors.append(f"第 {ln} 行：作品 ID 与第 {seen[key]} 行重复")
        elif g("url") in urls: errors.append(f"第 {ln} 行：链接与第 {urls[g('url')]} 行重复（同 BV 不同分集请在 id 加 _pN）")
        u = urlsplit(g("url"))
        if u.scheme not in {"http", "https"} or not u.netloc: errors.append(f"第 {ln} 行：原链接无效")
        st = g("status")
        if st not in {"有正文", "失效", "受限", "待核"}: errors.append(f"第 {ln} 行：status 非法“{st}”")
        if not g("location"): errors.append(f"第 {ln} 行：location 为空（写时间段、页码或缺失原因）")
        if st == "有正文":
            if not g("summary"): errors.append(f"第 {ln} 行：有正文但没有摘要")
            elif len(g("summary")) < 20: warns.append(f"第 {ln} 行：摘要过短，读者无法不看原片就理解")
            if not TS.search(g("location")) and "页" not in g("location") and "全片" not in g("location"):
                warns.append(f"第 {ln} 行：location 没有时间码或页码")
        seen.setdefault(key, ln); urls.setdefault(g("url"), ln)
        counts[st] += 1
        if st == "有正文" and not g("dup_of"): topics[g("topic") or "（未分主题）"] += 1
        if g("stage"): stages[g("stage")] += 1
if not counts: errors.append("台账为空")
print("状态：", dict(counts))
if stages: print("阶段：", dict(stages))
if topics:
    print("主题（有正文、去重后）：", dict(topics.most_common()))
    for t, n in topics.items():
        if n < a.min_topic: warns.append(f"主题“{t}”只有 {n} 条，结论可能偏薄；补充语料或检查是否被归到其他主题")
    top = topics.most_common(1)[0]
    if top[1] > 0.6 * sum(topics.values()): warns.append(f"主题“{top[0]}”占比超过 60%，检查分类是否过粗")
for w in warns[:40]: print("⚠️", w)
if len(warns) > 40: print(f"⚠️ 另有 {len(warns) - 40} 条警告")
if errors: raise SystemExit("\n".join(errors))
print("✅ 结构检查通过（内容准确性仍需对照原片）")

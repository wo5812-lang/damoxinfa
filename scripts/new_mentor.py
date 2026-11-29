#!/usr/bin/env python3
"""为另一位前辈生成同款决策框架 Skill 骨架。
用法：
  python3 scripts/new_mentor.py "前辈名" --slug mentor-xyz --out ./ [--domains 团队,产品,融资,增长]
生成：
  <slug>/SKILL.md、README.md、references/{framework,redlines,coaching,distill-method,project-teardown}.md、
  evals/cases.md、scripts/check_clean.py、_private/（原始素材目录，已加入 .gitignore）"""
import argparse, datetime, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TPL = HERE / "templates" / "mentor-skill"
CARD = """### {domain}

**{prefix}1 （卡名：一个具体的决策场景）**
- 触发信号：
- 先问：
- 默认倾向：
- 反转条件：
- 最小验证：

**{prefix}2 ……**
"""

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("name"); ap.add_argument("--slug", required=True); ap.add_argument("--out", default=".")
ap.add_argument("--domains", default="团队,AI,创业,内容增长")
ap.add_argument("--force", action="store_true")
a = ap.parse_args()
if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", a.slug):
    sys.exit("slug 只能用小写字母、数字和连字符，例如 mentor-xyz")
dst = Path(a.out).resolve() / a.slug
if dst.exists() and not a.force:
    sys.exit(f"{dst} 已存在；加 --force 覆盖")
domains = [d.strip() for d in a.domains.split(",") if d.strip()]
sections = "\n".join(CARD.format(domain=d, prefix=chr(65 + i)) for i, d in enumerate(domains))
vals = {"{{NAME}}": a.name, "{{SLUG}}": a.slug, "{{DATE}}": datetime.date.today().isoformat(),
        "{{DOMAINS}}": "、".join(domains), "{{DOMAIN_SECTIONS}}": sections}

def render(src, out):
    s = src.read_text(encoding="utf-8")
    for k, v in vals.items(): s = s.replace(k, v)
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(s, encoding="utf-8")

if dst.exists(): shutil.rmtree(dst)
render(TPL / "SKILL.md.tpl", dst / "SKILL.md")
render(TPL / "README.md.tpl", dst / "README.md")
render(TPL / "framework.md.tpl", dst / "references/framework.md")
render(TPL / "redlines.md.tpl", dst / "references/redlines.md")
render(TPL / "evals.md.tpl", dst / "evals/cases.md")
for f in ("coaching.md", "distill-method.md", "project-teardown.md"):
    shutil.copy(HERE / "references" / f, dst / "references" / f)
(dst / "scripts").mkdir(exist_ok=True)
shutil.copy(HERE / "scripts" / "check_clean.py", dst / "scripts" / "check_clean.py")
(dst / "_private").mkdir(exist_ok=True)
(dst / "_private" / "README.md").write_text(
    "# 原始素材区（不分享）\n\n视频、转写、截图、链接台账、私有逐条笔记都放这里。\n"
    "本目录已写入 .gitignore，打包时也要排除。\n", encoding="utf-8")
(dst / ".gitignore").write_text("_private/\n*.mp4\n*.mov\n*.srt\n*.vtt\n*.wav\n*.m4a\n.DS_Store\n", encoding="utf-8")
print(f"✅ 已生成 {dst}")
print("下一步：把素材放进 _private/ → 按 references/distill-method.md 蒸馏 → 填 framework.md / redlines.md / evals → 运行 scripts/check_clean.py")

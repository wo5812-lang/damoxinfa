#!/usr/bin/env python3
"""从 references/framework.md 和 references/redlines.md 生成纯框架版交互决策地图（HTML + OPML）。
用法：python3 scripts/build_framework_map.py [--out map] [--title 创业决策思路框架地图]"""
import argparse, json, re
from pathlib import Path
from xml.sax.saxutils import quoteattr

HERE = Path(__file__).resolve().parent.parent

def parse_framework(path: Path):
    txt = path.read_text(encoding="utf-8")
    moves, cards = [], []
    # parse 7 moves table
    for line in txt.splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|$", line)
        if m:
            moves.append({"id": int(m.group(1)), "name": m.group(2), "desc": m.group(3), "pitfall": m.group(4)})
    # parse domains and cards
    cur_domain = ""
    cur_card = None
    for line in txt.splitlines():
        dm = re.match(r"^###\s+(.+?)(?:（.*）)?$", line)
        if dm:
            cur_domain = dm.group(1).strip()
            continue
        cm = re.match(r"^\*\*([A-Z]\d+)\s+(.+?)\*\*$", line)
        if cm:
            if cur_card: cards.append(cur_card)
            cur_card = {"code": cm.group(1), "title": cm.group(2), "domain": cur_domain,
                        "ask": "", "lean": "", "reverse": "", "verify": ""}
            continue
        if cur_card:
            for k, prefix in (("ask", "- 先问："), ("lean", "- 倾向："), ("reverse", "- 反转："), ("verify", "- 验证：")):
                if line.startswith(prefix):
                    cur_card[k] = line[len(prefix):].strip()
    if cur_card: cards.append(cur_card)
    return moves, cards

def parse_redlines(path: Path):
    txt = path.read_text(encoding="utf-8")
    general, evidence = [], []
    in_gen = False
    for line in txt.splitlines():
        if line.startswith("## 一、"): in_gen = True; continue
        if line.startswith("## 二、"): in_gen = False; continue
        if in_gen:
            m = re.match(r"^\d+\.\s+\*\*(.+?)\*\*[：:]?(.*)$", line)
            if m: general.append({"title": m.group(1), "desc": m.group(2).strip()})
        else:
            m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$", line)
            if m and m.group(1) not in ("看到的现象", "---") and not set(m.group(1)) <= {"-"}:
                evidence.append({"signal": m.group(1), "not_proof": m.group(2), "replace": m.group(3)})
    return general, evidence

HTML_TPL = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#0b1220;--panel:#111a2e;--line:#22304d;--text:#dfe7f5;--mute:#8a9ab8;--acc:#6ea8ff;--gold:#f2c46d;--red:#ff7b89;--mint:#7ee0b5;
--d-团队:#7ee0b5;--d-AI:#8fb4ff;--d-创业:#f2c46d;--d-内容增长:#f59ac0;--d-个人成长与复盘:#c59bff}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(1200px 600px at 80% -10%,#1a2950 0,transparent 60%),var(--bg);color:var(--text);font:15px/1.65 -apple-system,"PingFang SC","Hiragino Sans GB",sans-serif}
header{padding:28px 32px 12px}h1{margin:0;font-size:26px;letter-spacing:1px}.sub{color:var(--mute);font-size:13px;margin-top:4px}
.stats{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.stat{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:8px 14px}.stat b{font-size:18px;display:block}.stat span{font-size:12px;color:var(--mute)}
.wrap{display:grid;grid-template-columns:250px 1fr;gap:20px;padding:12px 32px 48px}
aside{position:sticky;top:12px;align-self:start;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}
input[type=search]{width:100%;padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:#0a1426;color:var(--text);font-size:14px;outline:none}input[type=search]:focus{border-color:var(--acc)}
.nav{display:flex;justify-content:space-between;align-items:center;padding:9px 10px;margin-top:6px;border-radius:9px;cursor:pointer;border:1px solid transparent}
.nav:hover{background:#16223b}.nav.on{border-color:var(--c);background:#16223b}.dot{width:9px;height:9px;border-radius:50%;background:var(--c);display:inline-block;margin-right:8px}
.nav small{color:var(--mute)}.hint{margin-top:16px;font-size:12px;color:var(--mute);line-height:1.7;border-top:1px solid var(--line);padding-top:12px}
section{margin-bottom:28px}section h2{font-size:17px;margin:4px 0 12px;color:var(--gold)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px}
.move{background:linear-gradient(160deg,#152245,#0f1a31);border:1px solid var(--line);border-radius:12px;padding:14px}
.move b{display:block;margin-bottom:4px;color:var(--text)}.move p{margin:4px 0;font-size:13.5px;color:var(--mute)}.move .pit{color:#f5a3a3;font-size:12.5px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:12px}
.card{border:1px solid var(--line);border-left:3px solid var(--c);border-radius:12px;padding:14px 16px;background:var(--panel)}
.card h3{margin:0 0 8px;font-size:15.5px;display:flex;align-items:center;gap:8px}.code{font-size:12px;padding:1px 7px;border-radius:6px;border:1px solid var(--c);color:var(--c)}
.row{font-size:13.5px;margin:6px 0}.row b{color:var(--mute);font-weight:600;margin-right:4px}
.redbox{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.rpanel{background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--red);border-radius:12px;padding:14px 16px}
.rpanel h3{margin:0 0 10px;font-size:15px;color:var(--red)}.rpanel ul{margin:0;padding-left:18px;font-size:13.5px}.rpanel li{margin:6px 0}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{border-bottom:1px solid var(--line);padding:7px 6px;text-align:left}th{color:var(--mute)}
mark{background:#f2c46d44;color:inherit;border-radius:3px}.empty{color:var(--mute);padding:28px;text-align:center}
@media(max-width:860px){.wrap,.redbox{grid-template-columns:1fr}aside{position:static}}
</style></head><body>
<header><h1>__TITLE__</h1>
<div class="sub">纯抽象决策框架（不含原话与原始语料）· 底层动作 → 决策卡 → 红线清单 · 按场景检索即可套用</div>
<div class="stats" id="stats"></div></header>
<div class="wrap">
<aside>
<input type="search" id="q" placeholder="搜索场景、关键词或卡号（如 A3、合伙人）…">
<div id="nav"></div>
<div class="hint">使用顺序：<br>1. 先过红线（命中即停）<br>2. 用 7 个底层动作定性<br>3. 选 1～2 张卡看「先问」和「反转」<br>4. 挑一个本周最小验证</div>
</aside>
<main>
<section id="secMoves"><h2>七个底层动作</h2><div class="grid" id="moves"></div></section>
<section><h2 id="cTitle">决策卡</h2><div class="cards" id="cards"></div></section>
<section id="secRed"><h2>红线清单</h2><div class="redbox" id="red"></div></section>
</main></div>
<script>
const D=/*DATA*/null;
const $=s=>document.querySelector(s), esc=s=>(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const DOMS=[...new Set(D.cards.map(c=>c.domain))];
let dom="全部", q="";
const col=d=>`var(--d-${d}, var(--acc))`;
const hl=s=>{s=esc(s);if(!q)return s;return s.replace(new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"),"gi"),m=>`<mark>${m}</mark>`)};
$("#stats").innerHTML=[["底层动作",D.moves.length],["决策卡",D.cards.length],["通用红线",D.general.length],["证据红线",D.evidence.length],...DOMS.map(d=>[d,D.cards.filter(c=>c.domain==d).length])].map(([k,v])=>`<div class="stat"><b>${v}</b><span>${k}</span></div>`).join("");
$("#moves").innerHTML=D.moves.map(m=>`<div class="move"><b>${m.id}. ${esc(m.name)}</b><p>${esc(m.desc)}</p><div class="pit">常见误区：${esc(m.pitfall)}</div></div>`).join("");
$("#red").innerHTML=`<div class="rpanel"><h3>通用红线（命中即停）</h3><ul>${D.general.map(g=>`<li><b>${esc(g.title)}</b>${g.desc?"："+esc(g.desc):""}</li>`).join("")}</ul></div>
<div class="rpanel"><h3>证据红线（不能单独当证据）</h3><table><tr><th>现象</th><th>不能证明</th><th>换成什么</th></tr>${D.evidence.map(e=>`<tr><td>${esc(e.signal)}</td><td>${esc(e.not_proof)}</td><td>${esc(e.replace)}</td></tr>`).join("")}</table></div>`;
function drawNav(){
  $("#nav").innerHTML=["全部",...DOMS].map(d=>{
    const n=d=="全部"?D.cards.length:D.cards.filter(c=>c.domain==d).length;
    return `<div class="nav ${d==dom?"on":""}" style="--c:${d=="全部"?"var(--acc)":col(d)}" data-d="${d}"><span><i class="dot"></i>${d}</span><small>${n}</small></div>`;
  }).join("");
  document.querySelectorAll(".nav").forEach(el=>el.onclick=()=>{dom=el.dataset.d;render()});
}
function render(){
  drawNav();
  const ks=q?q.split(/\s+/):[];
  const list=D.cards.filter(c=>(dom=="全部"||c.domain==dom)&&(!ks.length||ks.every(k=>(c.code+" "+c.title+" "+c.domain+" "+c.ask+" "+c.lean+" "+c.reverse+" "+c.verify).toLowerCase().includes(k))));
  $("#secMoves").style.display=q?"none":"";
  $("#secRed").style.display=q?"none":"";
  $("#cTitle").textContent=(q?`搜索「${q}」`:dom+" · 决策卡")+`（${list.length}）`;
  if(!list.length){$("#cards").innerHTML='<div class="empty">没有匹配的卡片，换个关键词试试</div>';return}
  $("#cards").innerHTML=list.map(c=>`<div class="card" style="--c:${col(c.domain)}">
    <h3><span class="code">${esc(c.code)}</span>${hl(c.title)}</h3>
    <div class="row"><b>先问：</b>${hl(c.ask)}</div>
    <div class="row"><b>倾向：</b>${hl(c.lean)}</div>
    ${c.reverse?`<div class="row"><b>反转：</b>${hl(c.reverse)}</div>`:""}
    ${c.verify?`<div class="row"><b>验证：</b>${hl(c.verify)}</div>`:""}
  </div>`).join("");
}
let tm;$("#q").oninput=e=>{clearTimeout(tm);tm=setTimeout(()=>{q=e.target.value.trim().toLowerCase();render()},150)};
render();
</script></body></html>
"""

def build_opml(title, moves, cards, general, evidence):
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         f'<opml version="2.0"><head><title>{title}</title></head><body>',
         f'<outline text={quoteattr(title)}>']
    o.append(f'<outline text="七个底层动作（{len(moves)}）">')
    for m in moves:
        t = f"{m['id']}. {m['name']}"
        n = m["desc"] + "\n常见误区：" + m["pitfall"]
        o.append(f'<outline text={quoteattr(t)} _note={quoteattr(n)}/>')
    o.append("</outline>")
    doms = list(dict.fromkeys(c["domain"] for c in cards))
    for d in doms:
        ds = [c for c in cards if c["domain"] == d]
        o.append(f'<outline text={quoteattr(f"{d}（{len(ds)}）")}>')
        for c in ds:
            t = f"{c['code']} {c['title']}"
            note = f"先问：{c['ask']}\n倾向：{c['lean']}\n反转：{c['reverse']}\n验证：{c['verify']}"
            o.append(f'<outline text={quoteattr(t)} _note={quoteattr(note)}/>')
        o.append("</outline>")
    o.append(f'<outline text="红线清单（{len(general)} 通用 + {len(evidence)} 证据）">')
    o.append('<outline text="通用红线（命中即停）">')
    for g in general:
        o.append(f'<outline text={quoteattr(g["title"])} _note={quoteattr(g["desc"])}/>')
    o.append('</outline><outline text="证据红线（不能单独当证据）">')
    for e in evidence:
        t = f"{e['signal']} ≠ {e['not_proof']}"
        o.append(f'<outline text={quoteattr(t)} _note={quoteattr("换成：" + e["replace"])}/>')
    o.append("</outline></outline></outline></body></opml>")
    return "\n".join(o)

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--out", default="map")
ap.add_argument("--title", default="damoxinfa · 创业决策思路框架地图")
a = ap.parse_args()

moves, cards = parse_framework(HERE / "references/framework.md")
general, evidence = parse_redlines(HERE / "references/redlines.md")
out = HERE / a.out; out.mkdir(parents=True, exist_ok=True)
payload = {"moves": moves, "cards": cards, "general": general, "evidence": evidence}
html = HTML_TPL.replace("__TITLE__", a.title).replace("/*DATA*/null", json.dumps(payload, ensure_ascii=False))
(out / "决策框架地图.html").write_text(html, encoding="utf-8")
(out / "决策框架地图.opml").write_text(build_opml(a.title, moves, cards, general, evidence), encoding="utf-8")
print(f"✅ 已生成 {out}/决策框架地图.html 与 .opml（{len(moves)} 动作，{len(cards)} 决策卡，{len(general)+len(evidence)} 红线）")

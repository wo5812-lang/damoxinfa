# damoxinfa · 决策思路框架与通用蒸馏工作流（开源版）

受鲁大魔公开分享启发，由整理者**用自己的话**抽象出的创业决策框架，外加一套可直接跑起来的通用蒸馏工具链，帮你把任何佩服的行业前辈拆成同款 Skill。

- **拿来就能用**：7 个底层动作、**40 张决策卡**（团队 / AI / 创业 / 内容增长 / 个人成长与复盘）、红线清单、一页纸项目拆解表、**3 份完整实跑成品**、18 道测试题。
- **人眼也能直接查**：离线深色**交互决策地图 HTML** + 可导入 XMind/幕布的 **OPML**（由同一份框架自动生成）。
- **能拆别的前辈**：8 步通用蒸馏方法 + 脚手架脚本 + **口播转写流水线** + **穿搭/AIGC 视觉抽帧流水线** + 发布前泄露检查脚本。
- **零原始语料**：不含原视频、画面、截图、原话、转写、逐条语料和出处链接。

## 🚀 小白一键版（不用懂代码，30 秒上手）

如果你没装 Codex / Claude Code、也不想碰命令行，直接用下面两种方式：

1. **免下载在线网页版（手机/电脑直接点开搜 40 张决策卡和红线）**：
   👉 https://wo5812-lang.github.io/damoxinfa/
2. **单文件直接丢给任意 AI 用**：
   打开 [quickstart/小白直接粘贴版.md](quickstart/小白直接粘贴版.md)，点右上角复制全文（或下载后直接拖进对话框），发给 **豆包 / DeepSeek / Kimi / ChatGPT / 元宝**，接着说出你纠结的项目即可。

## 安装（技能包 + 脚本版）

**一键安装（macOS / Linux）**：下载仓库后运行 `bash install.sh`（Windows 双击 `install.bat`），会自动识别并安装到 Codex / Claude Code / Antigravity。

也可以手动把 `damoxinfa` 文件夹放到对应目录，然后新开对话：

| 工具 | 目录 |
|---|---|
| Codex | `~/.codex/skills/` |
| Claude Code | `~/.claude/skills/` |
| Antigravity | `~/.gemini/antigravity/skills/` 或工作区 `.agents/skills/` |

也可以用 `gh repo clone wo5812-lang/damoxinfa ~/.codex/skills/damoxinfa` 直接拉取。

## 用法一：拆自己的项目、定红线

直接对 AI 说：

> 用 damoxinfa 帮我拆这个项目：我做了一个 AI 知识库工具，评论区很多人催开源，我在考虑辞职全职做。先过红线，再告诉我最早缺证据的是哪一环、本周做什么验证。

> 带我填一份个人红线，然后按项目拆解工作表把这个项目过一遍。

想先看实际产出长什么样，可以直接打开 `examples/` 里的 3 份完整实跑：
- [兼职做 AI 博主，评论区催开源，该不该辞职全职？](examples/01-ai-blogger-fulltime.md)
- [第一个 AI 定制项目做成了，第二单还要重做，卖服务还是做 SaaS？](examples/02-ai-service-to-saas.md)
- [小团队忙不过来，该找合伙人、招人还是先改流程？](examples/03-hiring-vs-partner.md)

不想开对话时，直接浏览器打开 `map/决策框架地图.html` 按场景搜索决策卡，或把 `map/决策框架地图.opml` 导入脑图软件。

## 用法二：套这套结构拆另一位行业前辈

```sh
# 1. 生成新前辈的 Skill 骨架（自带 _private/ 隔离区与 .gitignore）
python3 scripts/new_mentor.py "某位前辈" --slug mentor-xyz --out ./ --domains 产品,团队,融资,增长

# 2. 按内容形态选用本地工具链（详见 tools/README.md）
#    口播/访谈类：tools/audio-pipeline/（自检 → 断点续跑取字幕或转写 → 台账校验）
#    穿搭/AIGC类：tools/visual-pipeline/（抽关键帧 → 去重拼联系表 → 视觉拆解规范）

# 3. 按 references/distill-method.md 抽象成底层动作、决策卡与红线

# 4. 生成纯框架版交互导图与 OPML
python3 scripts/build_framework_map.py

# 5. 发布前必须通过泄露检查（零链接、零时间码、零作品ID、零长引语、零媒体文件）
python3 scripts/check_clean.py ./mentor-xyz
```

## 目录结构

```
SKILL.md                        Skill 入口：两种用法的固定流程
references/
  framework.md                  7 个底层动作 + 40 张决策卡（5 个域）
  redlines.md                   通用红线、证据红线、个人红线模板
  project-teardown.md           一页纸项目拆解工作表
  coaching.md                   陪练、教思路、复盘的对话方式
  distill-method.md             把任何前辈蒸馏成同样结构的 8 步方法
examples/                       3 份原创场景的完整实跑成品
map/                            交互决策地图（HTML）与可编辑大纲（OPML）
tools/
  audio-pipeline/               口播/访谈类本地采集、转写、台账校验脚本
  visual-pipeline/              穿搭/AIGC 类抽帧、去重拼联系表与拆解规范
scripts/
  new_mentor.py                 一键生成新前辈 Skill 骨架
  build_framework_map.py        从 framework.md + redlines.md 自动生成 HTML/OPML
  check_clean.py                发布前泄露检查脚本
templates/mentor-skill/         新 Skill 模板
evals/cases.md                  18 道回归测试题
```

## 声明

本项目是个人学习后的抽象整理，**不是鲁大魔本人或其团队出品，也不代表其观点**。框架中的规则、例子和推演均由整理者撰写，不含任何原始内容。如相关方认为不妥，请提 Issue，会及时调整或删除。文档以 CC BY-NC 4.0 分享，脚本以 MIT 分享，详见 LICENSE。

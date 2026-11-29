# 决策思路框架（开源版）

受鲁大魔公开分享启发，由整理者**用自己的话**抽象出的创业决策框架，并附一套可以复用到任何行业前辈身上的蒸馏方法。

- **能直接用**：7 个底层动作、27 张决策卡（团队 / AI / 创业 / 内容增长）、红线清单、一页纸项目拆解工作表、14 道测试题。
- **能复用**：通用蒸馏方法，加一条命令生成新前辈的 Skill 骨架，再用泄露检查确认可以公开分享。
- **不包含**：原视频、画面、截图、原话、转写、逐条语料和出处链接。

## 安装

把 `damoxinfa` 文件夹放到对应目录，然后新开对话：

| 工具 | 目录 |
|---|---|
| Codex | `~/.codex/skills/` |
| Claude Code | `~/.claude/skills/` |
| Antigravity | `~/.gemini/antigravity/skills/` 或工作区 `.agents/skills/` |

## 用法一：拆自己的项目

> 用 damoxinfa 帮我拆这个项目：我做了一个 AI 知识库工具，评论区很多人催开源，我在考虑辞职全职做。先过红线，再告诉我最早缺证据的是哪一环、本周做什么验证。

> 带我填一份个人红线，然后按项目拆解工作表把这个项目过一遍。

## 用法二：拆另一位前辈

```sh
python3 scripts/new_mentor.py "某位前辈" --slug mentor-xyz --out ./ --domains 产品,团队,融资,增长
# 原始素材放进 mentor-xyz/_private/，按 references/distill-method.md 蒸馏
python3 scripts/check_clean.py ./mentor-xyz   # 发布前必须通过
```

## 目录

```
SKILL.md                      入口：两种用法的固定流程
references/framework.md       7 个底层动作 + 27 张决策卡
references/redlines.md        通用红线、证据红线、个人红线模板
references/project-teardown.md 一页纸项目拆解工作表
references/coaching.md        陪练、教思路、复盘的对话方式
references/distill-method.md  把任何前辈蒸馏成同样结构的 8 步方法
templates/mentor-skill/       新 Skill 模板
scripts/new_mentor.py         生成新前辈 Skill 骨架
scripts/check_clean.py        泄露检查（链接、时间码、ID、长引语、媒体文件）
evals/cases.md                14 道测试题
```

## 声明

本项目是个人学习后的抽象整理，**不是鲁大魔本人或其团队出品，也不代表其观点**。框架中的规则、例子和推演均由整理者撰写，不含任何原始内容。如相关方认为不妥，请提 Issue，会及时调整或删除。文档以 CC BY-NC 4.0 分享，脚本可自由使用，详见 LICENSE。

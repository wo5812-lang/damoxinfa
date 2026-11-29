#!/usr/bin/env bash
# damoxinfa 一键安装脚本（macOS / Linux）
# 用法：bash install.sh
set -e
REPO="https://github.com/wo5812-lang/damoxinfa.git"
INSTALLED=0

install_to() {
  local base="$1" label="$2"
  local target="$base/damoxinfa"
  mkdir -p "$base"
  if [ -d "$target/.git" ]; then
    echo "🔄 更新 $label：$target"
    git -C "$target" pull --ff-only
  elif [ -d "$target" ]; then
    echo "⚠️  $target 已存在且非 git 目录，跳过（如需覆盖请先手动删除）"
    return
  else
    echo "📦 安装到 $label：$target"
    git clone --depth 1 "$REPO" "$target"
  fi
  INSTALLED=$((INSTALLED + 1))
}

[ -d "$HOME/.codex" ] && install_to "$HOME/.codex/skills" "Codex"
[ -d "$HOME/.claude" ] && install_to "$HOME/.claude/skills" "Claude Code"
[ -d "$HOME/.gemini/antigravity" ] && install_to "$HOME/.gemini/antigravity/skills" "Antigravity"

if [ "$INSTALLED" -eq 0 ]; then
  echo "未检测到已安装的 Codex / Claude Code / Antigravity 目录，默认安装到 ~/.codex/skills/damoxinfa"
  install_to "$HOME/.codex/skills" "Codex"
fi

echo
echo "✅ 安装完成！新开一个对话，直接说："
echo "   用 damoxinfa 帮我拆这个项目，先过红线，再给本周最小验证。"

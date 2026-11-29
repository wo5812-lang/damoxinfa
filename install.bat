@echo off
chcp 65001 >nul
set REPO=https://github.com/wo5812-lang/damoxinfa.git
set TARGET=%USERPROFILE%\.codex\skills\damoxinfa

echo 正在安装 damoxinfa 到 %TARGET% ...
if not exist "%USERPROFILE%\.codex\skills" mkdir "%USERPROFILE%\.codex\skills"

if exist "%TARGET%\.git" (
  git -C "%TARGET%" pull --ff-only
) else (
  git clone --depth 1 "%REPO%" "%TARGET%"
)

echo.
echo [完成] 如使用 Claude Code，可将文件夹复制到 %USERPROFILE%\.claude\skills\damoxinfa
echo 新开对话直接说：用 damoxinfa 帮我拆这个项目，先过红线，再给本周最小验证。
pause

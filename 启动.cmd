@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
title KSTAR Brain - 王艺燃的第二大脑

echo.
echo   ============================================
echo    KSTAR Brain  ^|  王艺燃的第二大脑
echo   ============================================
echo.
echo    常用命令：
echo      brain status                 看系统状态
echo      brain brief --task "..."     生成喂给 AI 的循环包
echo      brain capture "..."          记一条原始输入
echo      brain search "..."           检索记忆
echo.
echo    完整命令：python tools/brain.py --help
echo.

cmd /k

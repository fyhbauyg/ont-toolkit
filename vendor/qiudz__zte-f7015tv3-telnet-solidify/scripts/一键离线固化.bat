@echo off
chcp 65001 >nul
cd /d %~dp0\..
echo ==========================================================
echo  中兴 F7015TV3 离线一键 Telnet 固化向导
echo  重要前提：请先【拔下光猫尾纤】，网线连接光猫 LAN 口后再继续！
echo ==========================================================
python -X utf8 scripts\auto_solidify_offline.py
pause

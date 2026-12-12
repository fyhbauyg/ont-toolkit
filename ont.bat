@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if "%~1"=="" (
  python tools\ont.py list
  echo.
  echo 用法示例:
  echo   ont.bat list --status verified
  echo   ont.bat info Hut-hzf__ung220z-tool
  echo   ont.bat probe 192.168.1.1
  echo   ont.bat run Hut-hzf__ung220z-tool -- -i 192.168.1.1 -u user
) else (
  python tools\ont.py %*
)
endlocal

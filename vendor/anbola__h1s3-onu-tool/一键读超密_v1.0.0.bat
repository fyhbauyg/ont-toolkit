@echo off
chcp 936 >nul
set PYTHONIOENCODING=gbk
title 冬阳 H1s-3 一键工具 v1.0.0 (默认只读，按需备份)
cd /d "%~dp0"
echo.
echo  ============================================================
echo   冬阳 H1s-3 一键工具 v1.0.0
echo   默认只读超密，不导出配置；需要备份时输入 B
echo  ============================================================
echo.
set "PYEXE="
if exist "%~dp0runtime\python.exe" set "PYEXE=%~dp0runtime\python.exe"
if defined PYEXE goto RUN
where py >nul 2>nul
if not errorlevel 1 goto TRYPY
where python >nul 2>nul
if not errorlevel 1 goto TRYPYTHON
goto NOPY
:TRYPY
py -3 -c "import sys" >nul 2>nul
if errorlevel 1 goto TRYPYTHON
set "PYEXE=py -3"
goto RUN
:TRYPYTHON
python -c "import sys" >nul 2>nul
if errorlevel 1 goto NOPY
set "PYEXE=python"
goto RUN
:RUN
echo  [i] 解释器: %PYEXE%
echo.
%PYEXE% "一键读超密_v1.0.0.py"
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto FAILED
echo.
echo  [i] 读取完成。本次未导出配置。
goto MENU
:FAILED
echo.
echo  [!] 读取失败（退出码 %RC%）。请按上方提示排查。
goto MENU
:NOPY
echo.
echo  [!] 未找到可用的 Python 解释器。
echo      请把 runtime 文件夹与 bat 放在同一目录。
goto MENU
:MENU
ver >nul
echo.
echo  ------------------------------------------------------------
echo   B + 回车 = 备份完整配置（tar.gz，不覆盖旧文件）
echo   Q + 回车 = 关闭窗口
echo   其他按键不会退出，可继续查看上面的信息
echo  ------------------------------------------------------------
set "CHOICE="
set /p "CHOICE=请输入: "
if errorlevel 1 goto CLOSE
if /i "%CHOICE%"=="Q" goto CLOSE
if /i "%CHOICE%"=="B" goto BACKUP
goto MENU
:BACKUP
if not defined PYEXE goto NOEXE
echo.
echo  [·] 开始备份完整配置...
%PYEXE% "导出光猫配置.py"
set "BRC=%ERRORLEVEL%"
if not "%BRC%"=="0" echo  [!] 备份失败（退出码 %BRC%）。
echo.
echo  [i] 备份步骤结束。可再输入 B 重试，或输入 Q 关闭窗口。
goto MENU
:NOEXE
echo.
echo  [!] 没有可用解释器，无法备份。
goto MENU
:CLOSE
echo.
echo  已关闭窗口。
exit /b 0

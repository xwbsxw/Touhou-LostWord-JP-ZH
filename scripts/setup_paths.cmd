@echo off
REM ============================================================
REM  东方归言录 汉化工程 —— 环境铺设脚本（Windows）
REM
REM  作用：把工程依赖的外部目录挂到 scripts/ 下，让脚本能直接运行。
REM        纯目录联接，不复制数据，不占额外空间。
REM
REM  用法：双击运行，或在 cmd 里执行本文件。
REM        若路径不同，改下面的 WORK 变量。
REM ============================================================
setlocal

set SCRIPT_DIR=%~dp0
set WORK=C:\Users\Administrator\Documents\deepseek-harness\default-workspace

echo.
echo 工程根目录 : "%SCRIPT_DIR%"
echo 工作区目录 : "%WORK%"
echo.

if not exist "%WORK%" (
  echo [错误] 工作区不存在：%WORK%
  echo        请修改本文件里的 WORK 变量后再运行。
  pause
  exit /b 1
)

call :link adtools
call :link lw_work
call :link out
call :link dumped

echo.
echo 完成。可用性检查：
if exist "%SCRIPT_DIR%adtools\platform-tools\adb.exe" (echo   adtools\platform-tools\adb.exe  OK) else (echo   adtools  缺失)
if exist "%SCRIPT_DIR%lw_work"                    (echo   lw_work                        OK) else (echo   lw_work  缺失)
echo.
pause
exit /b 0

:link
if exist "%SCRIPT_DIR%%1" (
  echo   %1 已存在，跳过
  exit /b 0
)
if not exist "%WORK%\%1" (
  echo   %1 在工作区里不存在，跳过
  exit /b 0
)
cmd /c mklink /J "%SCRIPT_DIR%%1" "%WORK%\%1" >nul
if errorlevel 1 (
  echo   %1 联接创建失败
) else (
  echo   %1 已联接
)
exit /b 0

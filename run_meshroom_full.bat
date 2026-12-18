@echo off
chcp 65001 >nul
REM ============================================
REM 用完整版 Meshroom 从图片序列重建 3D 模型
REM 自动定位完整版目录 + 设置 pipeline 模板路径
REM ============================================
setlocal

set "IMGDIR=D:\WorkBuddy缓存\2026-11-04-09-17-37\vi_slam_lab\meshroom_frames"
set "OUTDIR=D:\WorkBuddy缓存\2026-11-04-09-17-37\vi_slam_lab\meshroom_output"

REM 自动查找完整版 Meshroom 目录（含 meshroom_batch.exe 且带 aliceVision 工具的）
set "MESH="
for /d %%D in ("D:\Meshroom*full*" "D:\Meshroom*") do (
    if exist "%%D\meshroom_batch.exe" set "MESH=%%D"
)

if "%MESH%"=="" (
    echo [错误] 未找到完整版 Meshroom。请先下载解压 windows-full.zip。
    pause
    exit /b 1
)

echo [信息] Meshroom 目录: %MESH%

REM 设置 pipeline 模板路径（指向自带的 pipelines 目录，如果有）
if exist "%MESH%\share\meshroom\pipelines" (
    set "MESHROOM_PIPELINE_TEMPLATES_PATH=%MESH%\share\meshroom\pipelines"
)

cd /d "%MESH%"

echo [步骤] 开始重建，输入 %IMGDIR%，输出 %OUTDIR%
echo [提示] 首次运行会下载依赖 + 编译深度图，可能需要 10-30 分钟。

meshroom_batch.exe -i "%IMGDIR%" -p photogrammetry -o "%OUTDIR%"

echo.
echo [完成] 结果在: %OUTDIR%
pause

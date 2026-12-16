@echo off
REM Fill answer PPT (slide 7) from results/metrics.csv
REM Double-click to run. Auto switches to this script's folder.
cd /d "%~dp0"

echo ============================================
echo  Filling PPT...
echo ============================================

where py >nul 2>nul
if not errorlevel 1 (
  py python\fill_ppt.py
  goto :done
)

where python >nul 2>nul
if not errorlevel 1 (
  python python\fill_ppt.py
  goto :done
)

echo.
echo [ERROR] Python not found. Install Python 3 and add to PATH:
echo         https://www.python.org/downloads/
echo         Check "Add Python to PATH" during install.
pause
exit /b 1

:done
echo.
echo ============================================
echo  Done. PPT: docs\答辩PPT\答辩PPT.pptx
echo  Original backed up as .pptx.bak
echo ============================================
pause

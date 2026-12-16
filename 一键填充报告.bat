@echo off
REM Fill experiment report from results/metrics.csv
REM Double-click to run. Auto switches to this script's folder.
cd /d "%~dp0"

echo ============================================
echo  Filling report...
echo ============================================

where py >nul 2>nul
if not errorlevel 1 (
  py python\fill_report.py
  goto :done
)

where python >nul 2>nul
if not errorlevel 1 (
  python python\fill_report.py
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
echo  Done. Report: docs\实验报告.html
echo  Open it and press Ctrl+P to save as PDF.
echo ============================================
pause

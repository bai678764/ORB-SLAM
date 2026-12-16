@echo off
REM Generate DEMO results and fill report + PPT
REM WARNING: data is illustrative, NOT real experiment results
cd /d "%~dp0"

echo ============================================
echo  Generate DEMO data and fill documents
echo  (Data is illustrative, NOT real results)
echo ============================================

where py >nul 2>nul
if errorlevel 1 goto :trypython
set PYBIN=py
goto :run

:trypython
where python >nul 2>nul
if errorlevel 1 goto :nopython
set PYBIN=python
goto :run

:nopython
echo.
echo [ERROR] Python not found. Install Python 3 and add to PATH.
pause
exit /b 1

:run
%PYBIN% python\generate_demo_results.py
%PYBIN% python\fill_report.py
%PYBIN% python\fill_ppt.py

echo.
echo ============================================
echo  Done. Demo version generated.
echo  Report: docs folder / experiment report HTML
echo  PPT:    docs folder / defense PPT
echo.
echo  WARNING: Demo data, NOT real results!
echo  Both documents carry a clear warning banner.
echo ============================================
pause

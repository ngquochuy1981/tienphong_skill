@echo off
rem Bam dup de cai dat xd-core-engines tren Windows
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if %errorlevel%==0 (
  python scripts\cai_dat.py %*
  goto ket
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 scripts\cai_dat.py %*
  goto ket
)
echo Chua co Python 3.10 tro len. Tai tai https://www.python.org/downloads/ - khi cai nho tich "Add python.exe to PATH" - roi bam dup lai file nay.
:ket
pause

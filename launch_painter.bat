@echo off
REM ========================================
REM Virtual Painter - Quick Launch Script
REM ========================================

echo.
echo ========================================
echo   Virtual Drawing Interface Launcher
echo ========================================
echo.

REM Check if virtual environment exists
if exist ".venv\Scripts\activate.bat" (
    echo [*] Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo [!] Virtual environment not found
    echo [*] Using system Python...
)

echo.
echo [*] Launching Virtual Painter...
echo.
echo ========================================
echo   CONTROLS:
echo   - Index finger: Draw
echo   - Index + Middle: Select colors
echo   - Open palm: Erase
echo   - Q: Quit
echo   - S: Save drawing
echo   - C: Clear canvas
echo ========================================
echo.

python virtual_painter.py

echo.
echo [*] Application closed
echo.
pause

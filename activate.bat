@echo off
REM Semantic Analyzer Virtual Environment Activator
echo ========================================
echo Semantic Dependency Analyzer
echo Virtual Environment Activating...
echo ========================================
echo.

call venv\Scripts\activate.bat

echo.
echo ✓ Virtual environment activated!
echo.
echo Available commands:
echo   python main.py analyze [package] --ecosystem [pypi/npm]
echo   python main.py compare [package] [v1] [v2]
echo   python main.py deep-scan [package] --max-depth 5
echo   python main.py evasion-check [path]
echo.
echo Type 'deactivate' to exit virtual environment
echo ========================================

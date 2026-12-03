@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Building Rename_by_KADLex.exe ...
python -m PyInstaller --onefile --noconsole --name "Rename_by_KADLex" --icon "%~dp0assets\icon.ico" --collect-all tkinterdnd2 --collect-all customtkinter --add-data "%~dp0assets;assets" --distpath "%~dp0" --workpath "%TEMP%\pybuild_rename" --specpath "%TEMP%\pybuild_rename" --noconfirm "%~dp0Rename_by_KADLex.py"
if errorlevel 1 (
    echo.
    echo BUILD FAILED — see the messages above.
) else (
    echo.
    echo Done: %~dp0Rename_by_KADLex.exe
)
pause

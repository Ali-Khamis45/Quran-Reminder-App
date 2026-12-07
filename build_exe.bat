@echo off
rem Builds a standalone app in dist\QuranIsland\ (run QuranIsland.exe inside it).
cd /d "%~dp0"
".venv\Scripts\python.exe" -m pip install --quiet pyinstaller || exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed ^
    --name QuranIsland ^
    --icon "island\assets\icon.ico" ^
    --add-data "data\quran_dataset.csv;data" ^
    --add-data "data\adhkar.json;data" ^
    --add-data "data\ADHKAR_LICENSES.txt;data" ^
    --add-data "island\assets\fonts;island\assets\fonts" ^
    --collect-submodules winrt ^
    main.py || exit /b 1
echo.
echo Done: dist\QuranIsland\QuranIsland.exe

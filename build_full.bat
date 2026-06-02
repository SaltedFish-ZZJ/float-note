@echo off
chcp 437 > nul
title FloatNote Full Package Builder
echo ==========================================
echo  FloatNote Full Package Builder
echo ==========================================
echo.

set SRC=D:\HermesAgent\Workspace\float_note
set BUILD=D:\HermesAgent\Workspace\float_note\build_full
set ZIP=D:\HermesAgent\Workspace\float_note\FloatNote_Full.zip
set PY_VER=python310

:: Clean
echo [Step 1/7] Cleaning old build...
if exist "%BUILD%" rmdir /s /q "%BUILD%"
mkdir "%BUILD%\app"
mkdir "%BUILD%\python"
mkdir "%BUILD%\deps"

:: Copy source
echo [Step 2/7] Copying source files...
for %%f in (main.py config.py settings.py storage.py sticky_note.py resizer.py) do (
    copy /y "%SRC%\%%f" "%BUILD%\app\" >nul
)
echo {} > "%BUILD%\app\settings.json"

:: Download Python embeddable
echo [Step 3/7] Downloading Python 3.10...
set PY_ZIP=%BUILD%\py-embed.zip
powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.10.11/python-3.10.11-embed-amd64.zip' -OutFile '%PY_ZIP%'" 2>nul
if not exist "%PY_ZIP%" (
    echo ERROR: Cannot download Python. Check internet connection.
    pause
    exit /b 1
)

:: Extract Python
echo [Step 4/7] Extracting Python...
powershell -Command "Expand-Archive -Path '%PY_ZIP%' -DestinationPath '%BUILD%\python' -Force"
del "%PY_ZIP%"

:: Enable import site
echo import site >> "%BUILD%\python\%PY_VER%._pth"
echo Lib\site-packages >> "%BUILD%\python\%PY_VER%._pth"

:: Download dependencies as wheels using system python
echo [Step 5/7] Downloading dependencies...
"C:\Users\win\AppData\Local\Programs\Python\Python313\python.exe" -m pip download pystray pillow -d "%BUILD%\deps" --only-binary=:all: --platform win_amd64 --python-version 310 --abi cp310 2>nul
if not exist "%BUILD%\deps%\pystray*" (
    echo Trying without platform restriction...
    "C:\Users\win\AppData\Local\Programs\Python\Python313\python.exe" -m pip download pystray pillow -d "%BUILD%\deps%" 2>nul
)

:: Extract wheels into site-packages
echo [Step 6/7] Installing dependencies...
mkdir "%BUILD%\python\Lib"
mkdir "%BUILD%\python\Lib\site-packages"

for %%f in ("%BUILD%\deps%\*.whl") do (
    echo   Installing %%~nf...
    powershell -Command "Expand-Archive -Path '%%f' -DestinationPath '%BUILD%\python\Lib\site-packages' -Force" 2>nul
)

:: Create launcher
echo [Step 7/7] Creating launcher...
(
echo @echo off
echo chcp 437 ^> nul
echo cd /d "%%~dp0"
echo start "" "python\pythonw.exe" app\main.py
) > "%BUILD%\FloatNote.bat"

:: Create setup script
(
echo @echo off
echo chcp 437 ^> nul
echo.
echo   FloatNote Setup
echo   ===============
echo.
echo   Creating desktop shortcut...
echo.
echo set BAT=%%~dp0FloatNote.bat
echo set DESKTOP=%%USERPROFILE%%\Desktop
echo ^(
echo Set ws = CreateObject^("WScript.Shell"^)
echo Set lnk = ws.CreateShortcut^("%%DESKTOP%%\FloatNote.lnk"^)
echo lnk.TargetPath = "%%BAT%%"
echo lnk.WorkingDirectory = "%%~dp0"
echo lnk.Description = "FloatNote - Sticky Notes"
echo lnk.Save
echo ^) ^> "%%~dp0\_mk.vbs"
echo cscript //Nologo "%%~dp0\_mk.vbs"
echo del "%%~dp0\_mk.vbs"
echo.
echo   Done! Double click FloatNote.bat or desktop shortcut.
echo.
echo pause
) > "%BUILD%\setup.bat"

:: Verify
echo.
echo Verifying...
if exist "%BUILD%\python\pythonw.exe" (echo   [OK] Python runtime) else (echo   [FAIL] Python runtime)
if exist "%BUILD%\python\Lib\site-packages" (echo   [OK] Site packages) else (echo   [FAIL] Site packages)
if exist "%BUILD%\app\main.py" (echo   [OK] Source files) else (echo   [FAIL] Source files)
if exist "%BUILD%\FloatNote.bat" (echo   [OK] Launcher) else (echo   [FAIL] Launcher)
if exist "%BUILD%\setup.bat" (echo   [OK] Setup script) else (echo   [FAIL] Setup script)

:: Test the python can import deps
echo.
echo Testing Python imports...
"%BUILD%\python\python.exe" -c "import pystray; print('  [OK] pystray')" 2>nul || echo   [FAIL] pystray not found
"%BUILD%\python\python.exe" -c "import PIL; print('  [OK] pillow')" 2>nul || echo   [FAIL] pillow not found

:: Zip
echo.
echo Packing zip...
if exist "%ZIP%" del "%ZIP%"
powershell -Command "Compress-Archive -Path '%BUILD%\*' -DestinationPath '%ZIP%' -Force"

echo.
echo ==========================================
echo  Build complete!
echo ==========================================
echo.
echo  File: %ZIP%
echo.
for %%A in ("%ZIP%") do echo  Size: %%~zA bytes
echo.
echo  Give this zip to your friend.
echo  They just:
echo    1. Unzip
echo    2. Double click setup.bat
echo    3. Done
echo.
pause

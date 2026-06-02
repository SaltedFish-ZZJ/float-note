@echo off
chcp 437 > nul
echo ==========================================
echo FloatNote Packager
echo ==========================================
echo.

set SRC=D:\HermesAgent\Workspace\float_note
set DST=D:\HermesAgent\Workspace\float_note\dist_package
set ZIP=D:\HermesAgent\Workspace\float_note\FloatNote.zip

if exist "%DST%" rmdir /s /q "%DST%"
mkdir "%DST%"

echo Copying files...
copy /y "%SRC%\main.py" "%DST%\" >nul
copy /y "%SRC%\config.py" "%DST%\" >nul
copy /y "%SRC%\settings.py" "%DST%\" >nul
copy /y "%SRC%\storage.py" "%DST%\" >nul
copy /y "%SRC%\sticky_note.py" "%DST%\" >nul
copy /y "%SRC%\resizer.py" "%DST%\" >nul
copy /y "%SRC%\installer.py" "%DST%\" >nul
copy /y "%SRC%\install.bat" "%DST%\" >nul
copy /y "%SRC%\README.md" "%DST%\" >nul
copy /y "%SRC%\GUIDE.md" "%DST%\" >nul
copy /y "%SRC%\GUIDE_CN.txt" "%DST%\" >nul

echo {} > "%DST%\settings.json"

echo Zipping...
if exist "%ZIP%" del "%ZIP%"
powershell -Command "Compress-Archive -Path '%DST%\*' -DestinationPath '%ZIP%' -Force"

echo.
echo Done!
echo File: %ZIP%
echo.
echo After sending to friend:
echo 1. Unzip to any folder
echo 2. Double click install.bat
echo 3. Choose save location
echo 4. Click Install
echo 5. Desktop shortcut will appear
echo.
pause

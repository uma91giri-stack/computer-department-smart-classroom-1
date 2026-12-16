@echo off
setlocal EnableExtensions
title Smart Classroom - Video Converter
cd /d "%~dp0"

echo.
echo ================================================
echo       SMART CLASSROOM VIDEO CONVERTER
echo ================================================
echo.

if "%~1"=="" (
    echo Drag one video or GIF file onto this BAT file.
    echo Supported: MP4, MOV, AVI, MKV, WEBM, M4V, GIF
    echo.
    pause
    exit /b 1
)

set "SRC=%~f1"
if not exist "%SRC%" (
    echo ERROR: Input file was not found:
    echo "%SRC%"
    pause
    exit /b 1
)

for %%E in (mp4 mov avi mkv webm m4v gif) do (
    if /I "%~x1"==".%%E" goto :supported
)
echo ERROR: Unsupported file type: %~x1
echo Supported: MP4, MOV, AVI, MKV, WEBM, M4V, GIF
pause
exit /b 1

:supported
if not exist "%SRC%" exit /b 1

rem Find a genuinely unused clip name. Never overwrite clip9.bin.
set "OUT="
for %%N in (1 2 3 4 5 6 7 8 9) do (
    if not exist "..\clip%%N.bin" if not defined OUT set "OUT=..\clip%%N.bin"
)

if not defined OUT (
    echo ERROR: clip1.bin through clip9.bin already exist.
    echo Move or rename an old clip before converting another video.
    pause
    exit /b 1
)

rem Prefer the Python launcher, then fall back to python.exe.
where py >nul 2>nul
if not errorlevel 1 (
    set "PY=py -3"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo ERROR: Python was not found.
        echo Install Python 3 and enable "Add Python to PATH".
        pause
        exit /b 1
    )
    set "PY=python"
)

echo Input : "%SRC%"
echo Output: "%OUT%"
echo.
echo Conversion progress:
%PY% -c "import cv2, numpy, PIL" >nul 2>nul
if errorlevel 1 (
    echo ERROR: Required Python packages are missing.
    echo Run this command once:
    echo %PY% -m pip install --upgrade opencv-python pillow numpy
    pause
    exit /b 1
)

%PY% "video_to_frames.py" "%SRC%" -o "%OUT%" --preview
if errorlevel 1 (
    echo.
    echo ERROR: Conversion failed. The output file was not kept.
    echo Check the error message above and make sure the video can play
    echo on this computer.
    pause
    exit /b 1
)

echo.
echo ================================================
echo CONVERSION COMPLETED SUCCESSFULLY
echo ================================================
echo Output: "%OUT%"
echo Preview: "..\preview.png"
echo.
echo Copy the BIN file to the ROOT of the SD card.
echo Keep TARGET_FPS in the Arduino sketch at 12.
echo.
pause
exit /b 0

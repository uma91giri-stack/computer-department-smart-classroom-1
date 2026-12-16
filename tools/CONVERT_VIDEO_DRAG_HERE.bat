@echo off
setlocal EnableExtensions
title Smart Classroom - Video Converter
cd /d "%~dp0"

echo.
echo =====================================================
echo          SMART CLASSROOM VIDEO CONVERTER
echo =====================================================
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
    echo ERROR: Input file was not found: "%SRC%"
    pause
    exit /b 1
)

set "SUPPORTED=0"
for %%E in (mp4 mov avi mkv webm m4v gif) do (
    if /I "%~x1"==".%%E" set "SUPPORTED=1"
)
if "%SUPPORTED%"=="0" (
    echo ERROR: Unsupported file type: %~x1
    echo Supported: MP4, MOV, AVI, MKV, WEBM, M4V, GIF
    pause
    exit /b 1
)

set "OUT="
for %%N in (1 2 3 4 5 6 7 8 9) do (
    if not exist "%~dp0..\clip%%N.bin" if not defined OUT set "OUT=%~dp0..\clip%%N.bin"
)
if not defined OUT (
    echo ERROR: clip1.bin through clip9.bin already exist.
    echo Move or rename an old clip before converting another video.
    pause
    exit /b 1
)

where py >nul 2>nul
if not errorlevel 1 (
    set "PY=py -3"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo ERROR: Python 3 was not found.
        echo Install Python 3 and select "Add Python to PATH".
        pause
        exit /b 1
    )
    set "PY=python"
)

echo Input : "%SRC%"
echo Output: "%OUT%"
echo.
%PY% -c "import cv2, numpy, PIL" >nul 2>nul
if errorlevel 1 (
    echo ERROR: Required Python packages are missing.
    echo Run this once in Command Prompt:
    echo %PY% -m pip install --upgrade opencv-python pillow numpy
    pause
    exit /b 1
)

echo Starting conversion. The progress bar will appear below.
%PY% "%~dp0video_to_frames.py" "%SRC%" -o "%OUT%" --preview
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
    echo.
    echo ERROR: Conversion failed with exit code %RESULT%.
    echo The Python error message above should explain why.
    pause
    exit /b %RESULT%
)

echo.
echo =====================================================
echo             CONVERSION COMPLETED
echo =====================================================
echo BIN file: "%OUT%"
echo Preview : "%~dp0..\preview.png"
echo.
echo Copy the BIN file to the ROOT of the SD card.
echo Keep TARGET_FPS in video_player.ino matched to 12.
echo.
pause
exit /b 0

@echo off
rem ===========================================================================
rem  Drag and drop an MP4/MOV/AVI/GIF onto this file.
rem  It converts it to clipN.bin (next free number 1..9) + preview.png.
rem ===========================================================================
setlocal
cd /d "%~dp0"

if "%~1"=="" (
  echo.
  echo   HOW TO USE:  drag your video file and drop it ONTO this .bat file.
  echo.
  pause
  exit /b
)

set "SRC=%~1"
set "OUT=..\clip9.bin"
for %%i in (1 2 3 4 5 6 7 8 9) do (
  if not exist "..\clip%%i.bin" (
    set "OUT=..\clip%%i.bin"
    goto :convert
  )
)

:convert
echo.
echo   input : %SRC%
echo   output: %OUT%
echo.
python video_to_frames.py "%SRC%" -o "%OUT%" --preview
if errorlevel 1 (
  echo.
  echo   *** conversion failed - read the message above ***
  echo   If it says "could not open video", convert the file to H.264 mp4 first.
  pause
  exit /b
)
echo.
echo   DONE.  Now:
echo     1^) open the preview.png in this folder to check how it looks
echo     2^) copy  %OUT%  to the ROOT of the SD card (no folder)
echo.
pause

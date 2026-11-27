@echo off
chcp 936 >nul
setlocal enabledelayedexpansion
title Bejeweled 3 - Chinese Patch Installer
color 0A

echo.
echo  ==================================================
echo     Bejeweled 3 - Chinese Patch   v3
echo  ==================================================
echo.
echo  This will BACKUP your current main.pak,
echo  then replace it with the Chinese version.
echo.

if not exist "%~dp0main.pak" (
  echo  [ERROR] main.pak not found next to this script.
  echo          Please extract the whole archive first.
  pause
  exit /b 1
)

set "GAMEDIR="

rem ---------- 1) script sits inside the game folder ----------
if exist "%~dp0Bejeweled3.exe" set "GAMEDIR=%~dp0"

rem ---------- 2) Steam registry (per-user) ----------
if not defined GAMEDIR (
  for /f "tokens=2,*" %%A in ('reg query "HKCU\Software\Valve\Steam" /v SteamPath 2^>nul 2^>^&1 ^| findstr /i "SteamPath"') do (
    set "SP=%%B"
    set "SP=!SP:/=\!"
    if exist "!SP!\steamapps\common\Bejeweled 3\Bejeweled3.exe" set "GAMEDIR=!SP!\steamapps\common\Bejeweled 3"
  )
)

rem ---------- 3) Steam registry (machine-wide) ----------
if not defined GAMEDIR (
  for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\WOW6432Node\Valve\Steam" /v InstallPath 2^>nul 2^>^&1 ^| findstr /i "InstallPath"') do (
    set "SP=%%B"
    set "SP=!SP:/=\!"
    if exist "!SP!\steamapps\common\Bejeweled 3\Bejeweled3.exe" set "GAMEDIR=!SP!\steamapps\common\Bejeweled 3"
  )
)

rem ---------- 4) scan common locations on every drive ----------
if not defined GAMEDIR (
  for %%D in (C D E F G H I J) do (
    if not defined GAMEDIR if exist "%%D:\Program Files (x86)\Steam\steamapps\common\Bejeweled 3\Bejeweled3.exe" set "GAMEDIR=%%D:\Program Files (x86)\Steam\steamapps\common\Bejeweled 3"
    if not defined GAMEDIR if exist "%%D:\Program Files\Steam\steamapps\common\Bejeweled 3\Bejeweled3.exe" set "GAMEDIR=%%D:\Program Files\Steam\steamapps\common\Bejeweled 3"
    if not defined GAMEDIR if exist "%%D:\Steam\steamapps\common\Bejeweled 3\Bejeweled3.exe" set "GAMEDIR=%%D:\Steam\steamapps\common\Bejeweled 3"
    if not defined GAMEDIR if exist "%%D:\SteamLibrary\steamapps\common\Bejeweled 3\Bejeweled3.exe" set "GAMEDIR=%%D:\SteamLibrary\steamapps\common\Bejeweled 3"
    if not defined GAMEDIR if exist "%%D:\Games\Steam\steamapps\common\Bejeweled 3\Bejeweled3.exe" set "GAMEDIR=%%D:\Games\Steam\steamapps\common\Bejeweled 3"
    if not defined GAMEDIR if exist "%%D:\software\steam\steamapps\common\Bejeweled 3\Bejeweled3.exe" set "GAMEDIR=%%D:\software\steam\steamapps\common\Bejeweled 3"
  )
)

rem ---------- 5) ask the user ----------
if not defined GAMEDIR (
  echo  Game folder not found automatically.
  echo  Open Steam -^> Library -^> right-click "Bejeweled 3"
  echo    -^> Manage -^> Browse local files
  echo  then copy the address bar and paste it below.
  echo.
  set /p "GAMEDIR=Path: "
  call set "GAMEDIR=%%GAMEDIR:"=%%"
)

if defined GAMEDIR if "!GAMEDIR:~-1!"=="\" set "GAMEDIR=!GAMEDIR:~0,-1!"

if not exist "!GAMEDIR!\Bejeweled3.exe" (
  echo.
  echo  [ERROR] Bejeweled3.exe not found in:
  echo          !GAMEDIR!
  echo.
  pause
  exit /b 1
)

echo.
echo  Game folder: !GAMEDIR!
echo.

rem ---------- backup ----------
if exist "!GAMEDIR!\main.pak.bak" (
  echo  [1/2] Backup already exists - keeping main.pak.bak
) else (
  echo  [1/2] Backing up original main.pak ...
  copy /y "!GAMEDIR!\main.pak" "!GAMEDIR!\main.pak.bak" >nul
  if errorlevel 1 (
    echo.
    echo  [ERROR] Backup failed. Nothing was changed.
    pause
    exit /b 1
  )
  echo        Saved as main.pak.bak
)

rem ---------- install ----------
echo  [2/2] Installing Chinese patch ...
copy /y "%~dp0main.pak" "!GAMEDIR!\main.pak" >nul
if errorlevel 1 (
  echo.
  echo  [ERROR] Copy failed.
  echo          Make sure the game is fully closed and retry.
  pause
  exit /b 1
)

echo.
echo  ==================================================
echo    DONE - launch the game from Steam.
echo.
echo    To restore English:
echo      delete main.pak, rename main.pak.bak -^> main.pak
echo  ==================================================
echo.
pause

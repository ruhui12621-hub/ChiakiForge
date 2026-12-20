@echo off
setlocal DisableDelayedExpansion
set "root=%~dp0ChiakiForge"
if not exist "%root%\manifest.json" goto missing
if not exist "%root%\Chiaki\chiaki-ng-Win\chiaki.exe" goto missing
if not exist "%root%\OBS\bin\64bit\obs64.exe" goto missing
set "OBS_PLUGINS_PATH=%root%\video-plugins"
start "" /D "%root%\OBS\bin\64bit" "%root%\OBS\bin\64bit\obs64.exe"
exit /b %errorlevel%

:missing
echo Please extract the entire ZIP and keep this file next to the ChiakiForge folder.
pause
exit /b 1

@echo off
rem Tools\package_deck.bat [engine folder] : builds the Windows version, which the Steam Deck runs through Proton. Result: Dist\SteamDeck\Windows
setlocal
cd /d "%~dp0.."
set "UE=%~1"
if "%UE%"=="" if defined UE_ROOT set "UE=%UE_ROOT%"
if "%UE%"=="" set "UE=C:\Program Files\Epic Games\UE_5.8"
if not exist "%UE%\Engine\Build\BatchFiles\RunUAT.bat" (
  echo Unreal Engine 5.8 was not found in "%UE%".
  echo Install it, or run: Tools\package_deck.bat "D:\path\to\UE_5.8"
  exit /b 1
)
echo Building. The first run compiles every shader and can take an hour or more...
call "%UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="%CD%\ApexRally.uproject" -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -prereqs -archive -archivedirectory="%CD%\Dist\SteamDeck" -unattended -nop4 -utf8output
if errorlevel 1 (
  echo.
  echo The build failed. The reason is in the lines above, marked "error".
  exit /b 1
)
echo.
echo Done: copy the folder "%CD%\Dist\SteamDeck\Windows" to the Steam Deck and add ApexRally.exe to Steam.

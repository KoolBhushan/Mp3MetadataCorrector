@echo off
setlocal enabledelayedexpansion

title MP3 Metadata Corrector - Auto Folder Scanner
color 0A

echo ===============================================================================
echo        MP3 METADATA CORRECTOR - AUTOMATED BATCH FOLDER SCANNER
echo ===============================================================================
echo.

rem ---------------------------------------------------------------------------
rem 1. Locate mp3corrector.exe
rem ---------------------------------------------------------------------------
set "CORRECTOR_EXE="

rem Check custom environment variable
if defined MP3CORRECTOR_EXE (
    if exist "%MP3CORRECTOR_EXE%" (
        "%MP3CORRECTOR_EXE%" --version >nul 2>&1
        if !errorlevel! equ 0 set "CORRECTOR_EXE=%MP3CORRECTOR_EXE%"
    )
)

rem Check C:\Program Files\MP3 Metadata Corrector
if not defined CORRECTOR_EXE (
    if exist "C:\Program Files\MP3 Metadata Corrector\mp3corrector.exe" (
        "C:\Program Files\MP3 Metadata Corrector\mp3corrector.exe" --version >nul 2>&1
        if !errorlevel! equ 0 set "CORRECTOR_EXE=C:\Program Files\MP3 Metadata Corrector\mp3corrector.exe"
    )
)

rem Check %LOCALAPPDATA%\Programs\Mp3MetadataCorrector
if not defined CORRECTOR_EXE (
    if exist "%LOCALAPPDATA%\Programs\Mp3MetadataCorrector\mp3corrector.exe" (
        "%LOCALAPPDATA%\Programs\Mp3MetadataCorrector\mp3corrector.exe" --version >nul 2>&1
        if !errorlevel! equ 0 set "CORRECTOR_EXE=%LOCALAPPDATA%\Programs\Mp3MetadataCorrector\mp3corrector.exe"
    )
)

rem Check local build directory
if not defined CORRECTOR_EXE (
    if exist "%~dp0Mp3MetadataCorrector.Cli\bin\Release\net10.0\mp3corrector.exe" (
        "%~dp0Mp3MetadataCorrector.Cli\bin\Release\net10.0\mp3corrector.exe" --version >nul 2>&1
        if !errorlevel! equ 0 set "CORRECTOR_EXE=%~dp0Mp3MetadataCorrector.Cli\bin\Release\net10.0\mp3corrector.exe"
    )
)

rem Check next to this batch file
if not defined CORRECTOR_EXE (
    if exist "%~dp0mp3corrector.exe" (
        "%~dp0mp3corrector.exe" --version >nul 2>&1
        if !errorlevel! equ 0 set "CORRECTOR_EXE=%~dp0mp3corrector.exe"
    )
)

rem Check system PATH
if not defined CORRECTOR_EXE (
    for %%X in (mp3corrector.exe mp2corrector.exe) do (
        set "FOUND=%%~$PATH:X"
        if defined FOUND (
            "!FOUND!" --version >nul 2>&1
            if !errorlevel! equ 0 set "CORRECTOR_EXE=!FOUND!"
        )
    )
)

if not defined CORRECTOR_EXE (
    color 0C
    echo [ERROR] Could not find a working 'mp3corrector.exe' executable.
    echo Please make sure the app is installed or set the MP3CORRECTOR_EXE variable.
    echo.
    pause
    exit /b 1
)

echo [ENGINE FOUND] %CORRECTOR_EXE%
echo.

rem ---------------------------------------------------------------------------
rem 2. Determine target folder (Drag-and-Drop or manual input)
rem ---------------------------------------------------------------------------
set "TARGET_DIR=%~1"

if "%TARGET_DIR%"=="" (
    set /p "TARGET_DIR=Enter path to MP3 folder (or drag folder here): "
)

rem Remove surrounding quotes if present
set "TARGET_DIR=%TARGET_DIR:"=%"

if not exist "%TARGET_DIR%" (
    color 0C
    echo [ERROR] Target folder does not exist: "%TARGET_DIR%"
    echo.
    pause
    exit /b 1
)

echo.
echo ===============================================================================
echo Target Folder: "%TARGET_DIR%"
echo ===============================================================================
echo.

rem ---------------------------------------------------------------------------
rem 3. Parse optional flags or ask interactively
rem ---------------------------------------------------------------------------
set "EXTRA_FLAGS="
set "PROMPT_RENAME=1"

for %%A in (%*) do (
    if /i "%%A"=="--rename" (
        set "EXTRA_FLAGS=!EXTRA_FLAGS! --rename"
        set "PROMPT_RENAME=0"
    )
    if /i "%%A"=="-r" (
        set "EXTRA_FLAGS=!EXTRA_FLAGS! --rename"
        set "PROMPT_RENAME=0"
    )
    if /i "%%A"=="--dry-run" (
        set "EXTRA_FLAGS=!EXTRA_FLAGS! --dry-run"
    )
    if /i "%%A"=="--no-art" (
        set "EXTRA_FLAGS=!EXTRA_FLAGS! --no-art"
    )
)

if "%PROMPT_RENAME%"=="1" (
    set /p "DO_RENAME=Do you also want to rename files to 'Artist - Title.mp3'? (Y/N, default=N): "
    if /i "!DO_RENAME!"=="Y" set "EXTRA_FLAGS=!EXTRA_FLAGS! --rename"
)

echo.
echo Starting automatic metadata correction...
echo -------------------------------------------------------------------------------

rem ---------------------------------------------------------------------------
rem 4. Execute mp3corrector auto-fix
rem ---------------------------------------------------------------------------
"%CORRECTOR_EXE%" auto-fix "%TARGET_DIR%" %EXTRA_FLAGS%

echo.
echo ===============================================================================
echo Process completed!
echo ===============================================================================
echo.
pause

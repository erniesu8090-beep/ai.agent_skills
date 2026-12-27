@echo off
rem Deploy global skills from ai.agent_skills to all agent global skill directories
rem ASCII only. Supports Claude Code, Antigravity, Codex, and OpenCode.
setlocal enabledelayedexpansion
cd /d "%~dp0"

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "TS=%%i"

echo [DEPLOY] Checking machine profile...
set "IS_CONTROLLED=0"
set "FORCE_ALL=0"
if exist "%USERPROFILE%\.gemini\GEMINI.md" (
    findstr /b /c:"THIS MACHINE: controlled" "%USERPROFILE%\.gemini\GEMINI.md" >nul 2>&1 && set "IS_CONTROLLED=1"
)
for %%A in ("%~1" "%~2") do (
    if /i "%%~A"=="controlled" set "IS_CONTROLLED=1"
    if /i "%%~A"=="--controlled" set "IS_CONTROLLED=1"
    if /i "%%~A"=="home" set "IS_CONTROLLED=0"
    if /i "%%~A"=="dev" set "IS_CONTROLLED=0"
    if /i "%%~A"=="general" set "IS_CONTROLLED=0"
    if /i "%%~A"=="sandbox" set "IS_CONTROLLED=0"
    if /i "%%~A"=="all" (
        set "IS_CONTROLLED=0"
        set "FORCE_ALL=1"
    )
    if /i "%%~A"=="--all" (
        set "FORCE_ALL=1"
    )
)

set "HAS_CLAUDE=0"
set "HAS_CODEX=0"
if "%IS_CONTROLLED%"=="1" (
    echo [MODE] Controlled machine: deploying to Antigravity and OpenCode only ^(skipping Claude Code, Codex, and codex-imagegen-bridge^).
) else (
    if "%FORCE_ALL%"=="1" (
        set "HAS_CLAUDE=1"
        set "HAS_CODEX=1"
        echo [MODE] Force-all mode: deploying to all 4 agents ^(Claude Code, Antigravity, Codex, OpenCode^).
    ) else (
        where claude >nul 2>&1 && set "HAS_CLAUDE=1"
        if exist "%USERPROFILE%\.claude.json" set "HAS_CLAUDE=1"
        where codex >nul 2>&1 && set "HAS_CODEX=1"
        if exist "%USERPROFILE%\.codex\auth.json" set "HAS_CODEX=1"
        if exist "%USERPROFILE%\.codex\.desktop-created" set "HAS_CODEX=1"
        echo [MODE] Auto-detect mode: Antigravity=1 OpenCode=1 Claude=!HAS_CLAUDE! Codex=!HAS_CODEX!
    )
)

for %%S in (opencode-runner system-remnant-audit notebooklm flash-model-align frontend-suite deep-research) do (
    call :deploy_skill "%%S" "%USERPROFILE%\.gemini\config\skills\%%S" || goto :fail
    call :deploy_skill "%%S" "%USERPROFILE%\.config\opencode\skills\%%S" || goto :fail
    if "!HAS_CLAUDE!"=="1" call :deploy_skill "%%S" "%USERPROFILE%\.claude\skills\%%S" || goto :fail
    if "!HAS_CODEX!"=="1" call :deploy_skill "%%S" "%USERPROFILE%\.codex\skills\%%S" || goto :fail
)
if "%IS_CONTROLLED%"=="0" (
    if "!HAS_CLAUDE!"=="0" echo [SKIP] Claude Code not detected ^(use --all to force^).
    if "!HAS_CODEX!"=="0" echo [SKIP] Codex not detected ^(use --all to force^).
)
if "!HAS_CODEX!"=="1" (
    for %%S in (codex-imagegen-bridge) do (
        call :deploy_skill "%%S" "%USERPROFILE%\.gemini\config\skills\%%S" || goto :fail
        call :deploy_skill "%%S" "%USERPROFILE%\.config\opencode\skills\%%S" || goto :fail
        if "!HAS_CLAUDE!"=="1" call :deploy_skill "%%S" "%USERPROFILE%\.claude\skills\%%S" || goto :fail
    )
) else (
    echo [SKIP] codex-imagegen-bridge skipped ^(Codex not detected^).
)
call :remove_deprecated_skill "%USERPROFILE%\.claude\skills\frontend-design"
call :remove_deprecated_skill "%USERPROFILE%\.gemini\config\skills\frontend-design"
call :remove_deprecated_skill "%USERPROFILE%\.codex\skills\frontend-design"
call :remove_deprecated_skill "%USERPROFILE%\.config\opencode\skills\frontend-design"

echo.
echo [DONE] Global skills deployed successfully.
if not defined NO_PAUSE pause
exit /b 0

:deploy_skill
set "SKILL_NAME=%~1"
set "TARGET_DIR=%~2"
set "SRC_DIR=%CD%\global\%SKILL_NAME%"
set "SRC_FILE=%SRC_DIR%\SKILL.md"
set "DST_FILE=%TARGET_DIR%\SKILL.md"

if not exist "%SRC_FILE%" (
    echo [ERROR] Source skill file not found: %SRC_FILE%
    exit /b 1
)

call :sync_file "%SRC_FILE%" "%DST_FILE%" || exit /b 1

if exist "%SRC_DIR%\LICENSE.txt" (
    call :sync_file "%SRC_DIR%\LICENSE.txt" "%TARGET_DIR%\LICENSE.txt" || exit /b 1
)

if exist "%SRC_DIR%\USAGE.md" (
    call :sync_file "%SRC_DIR%\USAGE.md" "%TARGET_DIR%\USAGE.md" || exit /b 1
)

if exist "%SRC_DIR%\scripts" (
    for %%F in ("%SRC_DIR%\scripts\*") do (
        if /i not "%%~xF"==".pyc" (
            call :sync_file "%%~fF" "%TARGET_DIR%\scripts\%%~nxF" || exit /b 1
        )
    )
)

if exist "%SRC_DIR%\references" (
    for %%F in ("%SRC_DIR%\references\*") do (
        call :sync_file "%%~fF" "%TARGET_DIR%\references\%%~nxF" || exit /b 1
    )
)

if exist "%SRC_DIR%\themes" (
    for %%F in ("%SRC_DIR%\themes\*") do (
        call :sync_file "%%~fF" "%TARGET_DIR%\themes\%%~nxF" || exit /b 1
    )
)

if exist "%SRC_DIR%\examples" (
    for %%F in ("%SRC_DIR%\examples\*") do (
        if /i not "%%~xF"==".pyc" (
            call :sync_file "%%~fF" "%TARGET_DIR%\examples\%%~nxF" || exit /b 1
        )
    )
)
exit /b 0

:sync_file
set "F_SRC=%~1"
set "F_DST=%~2"
for %%D in ("%F_DST%") do set "F_DST_DIR=%%~dpD"
if not exist "%F_DST_DIR%" mkdir "%F_DST_DIR%" >nul 2>&1

if exist "%F_DST%" (
    fc /b "%F_SRC%" "%F_DST%" >nul 2>&1 && (
        echo [SKIP] %F_DST% is already up to date.
        exit /b 0
    ) || (
        copy /y "%F_DST%" "%F_DST%.%TS%.bak" >nul || exit /b 1
        echo [BACKUP] %F_DST%.%TS%.bak
        copy /y "%F_SRC%" "%F_DST%" >nul || exit /b 1
        echo [OK] %F_DST%
    )
) else (
    copy /y "%F_SRC%" "%F_DST%" >nul || exit /b 1
    echo [OK] %F_DST%
)
exit /b 0

:remove_deprecated_skill
set "DEP_DIR=%~1"
if exist "%DEP_DIR%" (
    rmdir /s /q "%DEP_DIR%" >nul 2>&1
    echo [REMOVED] %DEP_DIR%
)
exit /b 0

:fail
echo.
echo [ERROR] Deploy failed.
if not defined NO_PAUSE pause
exit /b 1

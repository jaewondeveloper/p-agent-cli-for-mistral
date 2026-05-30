@echo off
chcp 65001 >nul 2>&1
set "SCRIPTS=%APPDATA%\Python\Python312\Scripts"
for /f "delims=" %%V in ('python -c "import sys; print(sys.version_info.major)" 2^>nul') do set "PYMAJ=%%V"
for /f "delims=" %%V in ('python -c "import sys; print(sys.version_info.minor)" 2^>nul') do set "PYMIN=%%V"
if defined PYMAJ if defined PYMIN set "SCRIPTS=%APPDATA%\Python\Python%PYMAJ%%PYMIN%\Scripts"
if exist "%SCRIPTS%\p-agent-mistralcli.exe" (
  "%SCRIPTS%\p-agent-mistralcli.exe" %*
) else (
  echo [오류] p-agent-mistralcli가 설치되어 있지 않습니다. install.cmd 를 먼저 실행하세요.
  exit /b 1
)

#Requires -Version 5.1
$ErrorActionPreference = "Stop"

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
try { chcp 65001 | Out-Null } catch {}

$TotalSteps = 4

function Write-Title {
    param([string]$Text)
    Write-Host ""
    Write-Host "  $Text" -ForegroundColor Cyan
    Write-Host ("  " + ("-" * 42)) -ForegroundColor DarkGray
    Write-Host ""
}

function Write-StepDone {
    param([int]$Step, [string]$Message)
    Write-Host ("  [" + $Step + "/" + $TotalSteps + "] " + $Message + " ") -NoNewline
    Write-Host "완료" -ForegroundColor Green
}

function Write-StepFail {
    param([int]$Step, [string]$Message)
    Write-Host ("  [" + $Step + "/" + $TotalSteps + "] " + $Message + " ") -NoNewline
    Write-Host "실패" -ForegroundColor Red
}

function Get-PythonTag {
    $major = & python -c "import sys; print(sys.version_info.major)"
    $minor = & python -c "import sys; print(sys.version_info.minor)"
    if ($LASTEXITCODE -ne 0) { return $null }
    return ("Python" + $major.Trim() + $minor.Trim())
}

function Get-UserScriptsDir {
    $tag = Get-PythonTag
    if (-not $tag) { return $null }
    return (Join-Path (Join-Path (Join-Path $env:APPDATA "Python") $tag) "Scripts")
}

function Invoke-InstallStep {
    param(
        [int]$Step,
        [string]$Label,
        [string]$ProgressStatus,
        [int]$Percent,
        [scriptblock]$Action
    )
    Write-Progress -Id 1 -Activity "p-agent for Mistral 설치" -Status $ProgressStatus -PercentComplete $Percent
    try {
        & $Action
        if ($LASTEXITCODE -ne 0) {
            throw ("exit code " + $LASTEXITCODE)
        }
        Write-StepDone -Step $Step -Message $Label
    } catch {
        Write-StepFail -Step $Step -Message $Label
        throw
    } finally {
        Write-Progress -Id 1 -Activity "p-agent for Mistral 설치" -Completed
    }
}

function Test-Python {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) { return $null }

    $major = & python -c "import sys; print(sys.version_info.major)"
    $minor = & python -c "import sys; print(sys.version_info.minor)"
    if ($LASTEXITCODE -ne 0) { return $null }

    $majorNum = [int]$major.Trim()
    $minorNum = [int]$minor.Trim()
    if ($majorNum -lt 3 -or ($majorNum -eq 3 -and $minorNum -lt 10)) {
        return $null
    }
    return $python.Source
}

function Show-PythonMissing {
    Write-Host ""
    Write-Host "  Python을 찾을 수 없습니다." -ForegroundColor Red
    Write-Host ""
    Write-Host "  p-agent for Mistral을 사용하려면 Python 3.10 이상이 필요합니다."
    Write-Host ""
    Write-Host "  1. Python 설치" -ForegroundColor Yellow
    Write-Host "     https://www.python.org/downloads/"
    Write-Host ""
    Write-Host "  2. 설치 화면에서 아래 옵션을 꼭 체크하세요." -ForegroundColor Yellow
    Write-Host "     [v] Add python.exe to PATH"
    Write-Host ""
    Write-Host "  3. 설치 후 CMD를 새로 열고 install.cmd 를 다시 실행하세요."
    Write-Host ""
}

function Add-UserPath {
    param([string]$Directory)
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath -like ("*" + $Directory + "*")) {
        return $false
    }
    $parts = @()
    if ($userPath) {
        $parts = $userPath.Split(";") | Where-Object { $_ -and ($_ -ne $Directory) }
    }
    $newPath = ($parts + $Directory) -join ";"
    [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
    return $true
}

function Wait-ExitOnError {
    if ($Host.Name -eq "ConsoleHost" -and [Environment]::UserInteractive) {
        Write-Host ""
        Read-Host "  종료하려면 Enter 키를 누르세요"
    }
    exit 1
}

Clear-Host
Write-Title "p-agent for Mistral 설치"

try {
    $pythonPath = Test-Python
    if (-not $pythonPath) {
        Write-StepFail -Step 1 -Message "Python 확인"
        Show-PythonMissing
        Wait-ExitOnError
    }
    Write-StepDone -Step 1 -Message ("Python 확인 (" + $pythonPath + ")")

    Invoke-InstallStep -Step 2 -Label "패키지 준비" -ProgressStatus "pip 업데이트 중..." -Percent 30 -Action {
        python -m pip install --user --upgrade pip --quiet --disable-pip-version-check 2>&1 | Out-Null
    }

    $projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    Invoke-InstallStep -Step 3 -Label "p-agent for Mistral 설치" -ProgressStatus "패키지 설치 중..." -Percent 65 -Action {
        Push-Location $projectRoot
        try {
            python -m pip install --user . --quiet --disable-pip-version-check --no-warn-script-location 2>&1 | Out-Null
        } finally {
            Pop-Location
        }
    }

    $scriptsDir = Get-UserScriptsDir
    $cliPath = Join-Path $scriptsDir "p-agent-mistralcli.exe"
    if (-not (Test-Path -LiteralPath $cliPath)) {
        Write-StepFail -Step 4 -Message "실행 경로 설정"
        Write-Host ""
        Write-Host "  CLI 파일을 찾을 수 없습니다." -ForegroundColor Red
        Write-Host ("  " + $cliPath)
        Write-Host ""
        Wait-ExitOnError
    }

    $added = Add-UserPath -Directory $scriptsDir
    $env:Path = $scriptsDir + ";" + $env:Path
    if ($added) {
        Write-StepDone -Step 4 -Message "실행 경로 설정 (PATH 추가됨)"
    } else {
        Write-StepDone -Step 4 -Message "실행 경로 설정 (이미 등록됨)"
    }
} catch {
    if ($_.Exception.Message -like "exit code*") {
        Write-Host ""
        Write-Host "  설치 중 오류가 발생했습니다. Python과 인터넷 연결을 확인해 주세요." -ForegroundColor Red
        Write-Host ""
    }
    Wait-ExitOnError
}

Write-Host ""
Write-Host ("  " + ("-" * 42)) -ForegroundColor DarkGray
Write-Host ""
Write-Host "  설치가 완료되었습니다." -ForegroundColor Green
Write-Host ""
Write-Host "  새 CMD 창을 열고 아래 명령을 실행하세요."
Write-Host ""
Write-Host "    p-agent-mistralcli" -ForegroundColor Yellow
Write-Host ""
Write-Host "  지금 이 창에서 바로 실행하려면:"
Write-Host ""
Write-Host "    p-agent-mistralcli" -ForegroundColor Yellow
Write-Host ""

exit 0

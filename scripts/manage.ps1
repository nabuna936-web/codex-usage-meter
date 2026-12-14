[CmdletBinding()]
param(
    [ValidateSet('Setup','Launch','Build','InstallSkill')]
    [string]$Action = 'Launch',
    [string]$SkillsRoot
)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'The floating window requires Windows.' }
$packageRoot = Split-Path -Parent $PSScriptRoot
$appRoot = Join-Path $packageRoot 'assets\app'
$pythonPath = Join-Path $appRoot '.venv\Scripts\python.exe'
$pythonwPath = Join-Path $appRoot '.venv\Scripts\pythonw.exe'

function Invoke-CheckedPython {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Python command failed with exit code $LASTEXITCODE" }
}

switch ($Action) {
    'Setup' {
        if (-not (Test-Path -LiteralPath $pythonPath)) {
            if (Get-Command py.exe -ErrorAction SilentlyContinue) {
                Invoke-CheckedPython 'py.exe' @('-3.11','-m','venv',(Join-Path $appRoot '.venv'))
            } else { throw 'Install Python 3.11 with the Windows Python launcher first.' }
        }
        Invoke-CheckedPython $pythonPath @('-m','pip','install','-r',(Join-Path $appRoot 'requirements.txt'))
        Write-Output 'Ready. Run manage.ps1 -Action Launch to show the meter.'
    }
    'Launch' {
        if (-not (Test-Path -LiteralPath $pythonwPath)) { throw 'Run manage.ps1 -Action Setup first.' }
        $launchArgs = '"' + (Join-Path $appRoot 'main.py') + '"'
        Start-Process -FilePath $pythonwPath -ArgumentList $launchArgs -WorkingDirectory $appRoot -WindowStyle Hidden
    }
    'Build' {
        if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Run manage.ps1 -Action Setup first.' }
        Invoke-CheckedPython $pythonPath @('-m','pip','install','-r',(Join-Path $appRoot 'requirements-build.txt'))
        Push-Location -LiteralPath $appRoot
        try { Invoke-CheckedPython $pythonPath @('-m','PyInstaller','--noconfirm','CodexMeter.spec') }
        finally { Pop-Location }
        Write-Output (Join-Path $appRoot 'dist\CodexMeter')
    }
    'InstallSkill' {
        if (-not $SkillsRoot) {
            $codexRoot = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
            $SkillsRoot = Join-Path $codexRoot 'skills'
        }
        $target = Join-Path ([IO.Path]::GetFullPath($SkillsRoot)) 'codex-usage-meter'
        if (Test-Path -LiteralPath $target) { throw "Skill already exists at $target. Compare before updating." }
        if ($target.StartsWith($packageRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Choose a skills directory outside this package.'
        }
        New-Item -ItemType Directory -Path $target -Force | Out-Null
        foreach ($file in @('SKILL.md','README.md','PRIVACY.md','THIRD_PARTY_NOTICES.md','SOURCE_LICENSE.md','LICENSE','SERVICES.md','RELEASE_NOTES.md','.gitignore')) {
            Copy-Item -LiteralPath (Join-Path $packageRoot $file) -Destination $target
        }
        foreach ($dir in @('agents','references','scripts','licenses','docs')) {
            Copy-Item -LiteralPath (Join-Path $packageRoot $dir) -Destination $target -Recurse
        }
        $destApp = Join-Path $target 'assets\app'
        New-Item -ItemType Directory -Path $destApp -Force | Out-Null
        Get-ChildItem -LiteralPath $appRoot -File | Where-Object {
            $_.Extension -in '.py','.ico','.txt','.spec' -or $_.Name -eq 'LICENSE'
        } | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $destApp }
        Copy-Item -LiteralPath (Join-Path $appRoot 'icons') -Destination $destApp -Recurse
        Write-Output "Installed at $target. Reopen the skill picker if it is not yet listed."
    }
}

param(
    [string]$PythonExe = "python",
    [string]$OutputDir = ""
)

$ErrorActionPreference = "Stop"

$fallbackOutputDir = "$HOME\\.local\\bin"

if ([string]::IsNullOrWhiteSpace($OutputDir)) {
    $claudeCommand = Get-Command claude.exe -ErrorAction SilentlyContinue
    if ($claudeCommand -and $claudeCommand.Source) {
        $OutputDir = Split-Path -Parent $claudeCommand.Source
        Write-Host "Detected claude.exe in: $OutputDir"
    }
    else {
        $OutputDir = $fallbackOutputDir
        Write-Host "claude.exe not found, fallback output dir: $OutputDir"
    }
}

if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
}

# Build a standalone cccfg.exe from the package entry module.
& $PythonExe -m pip install -e .[build]
& $PythonExe -m PyInstaller --noconfirm --clean --onefile --name cccfg --distpath $OutputDir --paths src src/cccfg/__main__.py

Write-Host "Build completed: $(Join-Path $OutputDir 'cccfg.exe')"

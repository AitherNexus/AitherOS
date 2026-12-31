$ErrorActionPreference = "Stop"
Write-Host "Aither OS local builder" -ForegroundColor Magenta
if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) {
  throw "WSL2 is not installed. In an Administrator PowerShell, run: wsl --install -d Ubuntu"
}
$repo = (Get-Location).Path
if (-not (Test-Path (Join-Path $repo "scripts/build-local.sh"))) {
  throw "Open PowerShell in the AitherOS repository folder first."
}
$linuxPath = (& wsl.exe wslpath -a $repo).Trim()
if ($LASTEXITCODE -ne 0 -or -not $linuxPath) { throw "Could not translate the repository path into WSL." }
$escaped = $linuxPath.Replace("'", "'\''")
Write-Host "Starting the Linux build inside WSL2..." -ForegroundColor Cyan
& wsl.exe bash -lc "cd '$escaped' && bash scripts/build-local.sh"
if ($LASTEXITCODE -ne 0) { throw "Aither OS build failed. Review the WSL output above." }
Write-Host "Done. Your image is in the dist folder." -ForegroundColor Green

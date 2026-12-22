# SPDX-License-Identifier: MIT
# Runs the verification gate, pushes main, turns on GitHub Pages (main, root),
# then waits for the live URL. Requires git, python and the GitHub CLI (gh).
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

python tools/verify.py
if ($LASTEXITCODE -ne 0) { throw 'verify.py failed; nothing was pushed' }

git push -u origin main
if ($LASTEXITCODE -ne 0) { throw 'git push failed' }

$gh = (Get-Command gh -ErrorAction SilentlyContinue).Source
if (-not $gh) { $gh = Join-Path $env:ProgramFiles 'GitHub CLI\gh.exe' }
if (-not (Test-Path $gh)) { throw 'GitHub CLI (gh) not found; install it or open a new terminal' }

$remote = (git remote get-url origin)
if ($remote -notmatch 'github\.com[:/](.+?)(\.git)?$') { throw "origin is not a GitHub remote: $remote" }
$slug = $Matches[1]

$ErrorActionPreference = 'Continue'
& $gh api "repos/$slug/pages" *> $null
if ($LASTEXITCODE -ne 0) {
    & $gh api -X POST "repos/$slug/pages" -f 'source[branch]=main' -f 'source[path]=/' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'could not enable GitHub Pages' }
    Write-Host 'GitHub Pages enabled: main / (root)'
} else {
    Write-Host 'GitHub Pages was already enabled'
}

$url = (& $gh api "repos/$slug/pages" --jq .html_url)
Write-Host "Waiting for $url"
foreach ($i in 1..30) {
    try {
        $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10
        if ($r.StatusCode -eq 200 -and $r.Content -match 'Michael Van Camp') {
            Write-Host "LIVE: $url"
            exit 0
        }
    } catch { }
    Start-Sleep -Seconds 10
}
Write-Host "Pushed and enabled, but $url did not answer within 5 minutes. Check the Pages tab in the repo settings."
exit 1

$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
if (!(Test-Path frontend\dist\index.html)) {throw "Run setup.ps1 first"}
npm.cmd start
exit $LASTEXITCODE

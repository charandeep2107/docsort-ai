$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
Write-Host "Windows $env:PROCESSOR_ARCHITECTURE"
if ([int]((node -p "process.versions.node.split('.')[0]")) -lt 22) {throw "Install Node 24 LTS"}
if (!(Test-Path .venv\Scripts\python.exe)) {
  py -3.12 -m venv .venv
  if ($LASTEXITCODE) { throw "Install Python 3.12 x64" }
}
& .\.venv\Scripts\python.exe -m scripts.setup
exit $LASTEXITCODE

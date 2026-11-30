$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot | Split-Path -Parent)
@("profiles","logs","bin","models","tools","workspace","sessions","memory","books") | ForEach-Object {
  New-Item -ItemType Directory -Force -Path $_ | Out-Null
}
"GGUF_BUILD=1" | Set-Content -Encoding ascii profiles\build_env.txt
Write-Host "OK env"

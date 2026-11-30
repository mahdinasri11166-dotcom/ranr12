# Placeholder: full offline Python trees are prepared by workflow bootstrap steps
# Keep interface stable for modular CI
Write-Host "python offline trees: see workflow job steps (python38 + python311)"
if (Test-Path "installer\payload") { Write-Host "payload exists" } else { Write-Host "payload will be created by CI" }

# Modular build

```
build/run_all.ps1
build/steps/00_selftest.ps1
build/steps/10_detect_env.ps1
build/steps/30_pip_core.ps1
build/steps/35_pip_modern.ps1   # Win10/11 llama-cpp
build/steps/40_argos_packs.ps1
build/steps/50_tools_bootstrap.ps1
build/steps/60_prune_payload.ps1
build/steps/70_compile_nsis.ps1
```

Full offline EXE: `.github/workflows/build-nsis.yml`
Light CI: `.github/workflows/build-modular.yml`

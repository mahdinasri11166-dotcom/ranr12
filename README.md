# Elf Ranr 4.40.0

Local AI runner for **Windows 7 · 8 · 10 · 11**.

**توسعه نو** — newdevelopmentir@gmail.com

## Quick start
1. Build Setup via GitHub Actions → **Build NSIS Setup EXE**
2. Install → run **CHAT.bat** or desktop shortcut
3. Optional: put `.gguf` in `models` and Load
4. Repair / deps: **SETUP.bat** (once; not every launch)

## Windows 7
- Uses `python38` + **llama-server** (not llama-cpp-python on every start)
- Create empty file: `profiles\use_server.flag`
- Place `bin\llama-server-win7.exe` for model chat
- GUI opens without a model (RAG / web / tools)

## Model formats
- `.gguf` (recommended)
- `.safetensors` / HF folder, `.pt`/`.pth`, `.onnx` (optional deps)

## Logs
`logs\launch.log` — always check if the UI stays black

## Build (modular)
See `build/README.md` — steps in `build/steps/`, full offline installer via Actions **Build NSIS Setup EXE**.


## Windows 10 / 11
```bat
SETUP.bat
pip install -r requirements-modern.txt
```
Loads GGUF via **llama-cpp-python** (modern). Win7 still uses `llama-server` only.

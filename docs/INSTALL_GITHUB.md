# نصب از خروجی GitHub Actions

1. ریپو را push کنید (شاخه main).
2. Actions → **Build NSIS Setup EXE (Full Offline Win7-11)** → باید سبز شود.
3. Artifacts → **GGUF-Runner-NSIS-Setup** → `Elf-Ranr-Setup-*.exe` را دانلود کنید.
4. Setup را نصب کنید (پیشنهاد: مسیر پیش‌فرض Local AppData).
5. میانبر دسکتاپ یا **CHAT.bat** / **RUN_GUI.bat**.
6. اگر GUI نیامد: **SETUP.bat** یک‌بار، بعد `logs\launch.log`.

## Win10/11
- مدل GGUF با llama-cpp (requirements-modern در بیلد).
## Win7
- `profiles\use_server.flag` + در صورت نیاز `bin\llama-server-win7.exe`.
- بدون مدل هم چت ابزار / OSINT / ترمینال کار می‌کند.

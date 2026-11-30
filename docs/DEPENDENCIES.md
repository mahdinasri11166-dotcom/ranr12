# وابستگی‌های پایتون

| فایل | کاربرد |
|------|--------|
| `requirements-core.txt` | GUI اجباری |
| `requirements-win7.txt` | Win7 بدون llama-cpp |
| `requirements-optional.txt` | مدل محلی / HF / ONNX / Argos / API |
| `requirements.txt` | پیش‌فرض = core |

نصب:
```bat
python -m pip install -r requirements-core.txt
REM Win7:
python38\python.exe -m pip install -r requirements-win7.txt
REM اختیاری (Win10/11):
python -m pip install -r requirements-optional.txt
```

یا یک‌بار: `SETUP.bat` → `mandatory_setup.py`


## Windows 10 / 11
```bat
python -m pip install -r requirements-modern.txt
```
Includes core GUI + **llama-cpp-python>=0.2.90** for in-process GGUF.

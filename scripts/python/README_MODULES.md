# ماژول‌های Python

| پوشه/فایل | نقش |
|-----------|-----|
| `app_hub.py` | پوسته UI + هماهنگی |
| `chat_ui.py` `models_ui.py` `settings_ui.py` … | Mixinهای UI |
| `engine.py` `engine_server.py` | بارگذاری مدل (GGUF / server / HF / ONNX) |
| `agent_tools.py` | رجیستری ابزارها |
| `*_tools.py` | ابزارهای دامنه (OSINT، امنیت، …) |
| `mandatory_setup.py` | نصب اجباری یک‌باره |
| `model_formats.py` | کشف فرمت مدل |
| `hub_bootstrap.py` | bind تم و mixin |

ابزار جدید: فایل جدا + ثبت در `agent_tools.TOOLS`.


## ui/
| فایل | نقش |
|------|-----|
|  |  |
|  | تم مشترک |
|  | نسخه / bind |
---
## ui/
- ui/__init__.py — load_ui_mixins()
- ui/theme.py — shared theme
- ui/bootstrap.py — version/bind bridge

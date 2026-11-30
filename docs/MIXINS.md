# نقشه Mixinهای Elf Ranr

بارگذاری: `ui.load_ui_mixins()` → `hub_bootstrap.load_mixins()` → پایه‌های `AppHub`.

## هسته UI
| Mixin | ماژول | نقش |
|--------|--------|-----|
| SecurityToolsMixin | security_tools | toolbox / وضعیت امنیت |
| OsintUIMixin | osint_ui | صفحه OSINT |
| DoctorUIMixin | doctor_ui | عیب‌یابی |
| AgentUIMixin | agent_ui | ایجنت / elevated |
| GitUIMixin | git_ui | Git |
| SettingsUIMixin | settings_ui | تنظیمات |
| ModelsUIMixin | models_ui | لود/آنلود مدل |
| ChatUIMixin | chat_ui | چت و استریم |

## صفحات استخراج‌شده (`ui/pages/`)
| Mixin | فایل | نقش |
|--------|------|-----|
| HubPagesMixin | hub_pages.py | tools hub, home, sessions, term, about, api |
| TerminalFlowMixin | terminal_flow.py | اجرای خط ترمینال |
| SessionsFlowMixin | sessions_flow.py | مدیریت گفتگوها |
| AgentCommandsMixin | agent_commands.py | دستورات میانبر چت |
| Win7HelpersMixin | win7_helpers.py | llama-server / repair |
| ToolsDialogsMixin | tools_dialogs.py | کش، یادگیری، آپدیت |
| RouterUIMixin | router_ui.py | روتر دو‌مدله / first-run |

`app_hub.py` فقط پوسته، ناوبری و `__init__` را نگه می‌دارد.

# خطاهای دقیق راه‌اندازی Win7 (از لاگ/عکس)

## پیام‌های دیده‌شده
```
Using: ...\python38\python.exe
[WARN] llama_cpp missing — model load may fail until bootstrap
[BOOT] try llama-cpp-python==0.2.20
[BOOT] try llama-cpp-python==0.2.26
[BOOT] try llama-cpp-python==0.2.55
[BOOT] try llama-cpp-python==0.2.11
Starting Elf Ranr UI...
```

## معنی
| خط | علت | اصلاح 4.39.1+ |
|----|-----|----------------|
| llama_cpp missing | روی Win7 عمداً نباید نصب شود | skip + use_server.flag |
| BOOT try 0.2.x | pip چند نسخه در هر اجرا → گیر ۳۰دقیقه+ | حذف از RUN_GUI |
| Starting UI سپس سیاه | یا هنوز bootstrap، یا کرش CTK بدون traceback | لاگ + -u + صفحات تنبل |

## لاگ روی سیستم کاربر
`%LOCALAPPDATA%\Elf-Ranr\logs\launch.log`

## عملکرد Win7
- فقط python38
- بدون pip llama در launch
- ساخت صفحه چت اول؛ بقیه صفحات با باز شدن منو

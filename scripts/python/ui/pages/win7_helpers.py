# -*- coding: utf-8 -*-
"""Windows 7 llama-server helpers"""
from __future__ import annotations

class Win7HelpersMixin:

    def _open_bin_folder(self):
        import os, subprocess
        d = ROOT / "bin"
        d.mkdir(parents=True, exist_ok=True)
        readme = d / "README-WIN7.txt"
        try:
            if hasattr(os, "startfile"):
                os.startfile(str(d))
            else:
                subprocess.Popen(["xdg-open", str(d)])
            self.set_status("llama-server.exe سازگار با Win7 را در bin بگذارید")
        except Exception as e:
            messagebox.showerror("bin", str(e))

    def _repair_llama_win7(self):
        """Reinstall older llama-cpp-python for Windows 7 compatibility."""
        import os
        import subprocess
        import sys
        from pathlib import Path as _P
        bat = _P(ROOT) / "scripts" / "repair_llama_win7.bat"
        if bat.exists():
            try:
                subprocess.Popen(["cmd", "/c", str(bat)], cwd=str(_P(ROOT)))
                messagebox.showinfo(
                    "تعمیر Win7",
                    "پنجره تعمیر باز شد.\n"
                    "بعد از اتمام، برنامه را کامل ببندید و دوباره RUN_GUI را باز کنید.\n"
                    "سپس مدل را با ctx=1024 و GPU=0 لود کنید.\n\n"
                    "اگر باز هم خطا داد: این DLL برای ویندوز ۷ ساخته نشده — روی ویندوز ۱۰/۱۱ لود مدل پایدار است.\n"
                    "OSINT و ترمینال بدون مدل روی Win7 کار می‌کنند."
                )
                return
            except Exception:
                pass
        py = sys.executable
        self.set_status("تعمیر llama برای Win7…")
        def work():
            versions = ["0.2.20", "0.2.26", "0.2.55", "0.2.11"]
            log_lines = []
            try:
                subprocess.run([py, "-m", "pip", "uninstall", "-y", "llama-cpp-python"], capture_output=True, text=True, timeout=120)
            except Exception as e:
                log_lines.append(str(e))
            ok = False
            env = dict(os.environ)
            env["CMAKE_ARGS"] = "-DLLAMA_AVX=ON -DLLAMA_AVX2=OFF -DLLAMA_AVX512=OFF -DLLAMA_FMA=OFF"
            for ver in versions:
                try:
                    r = subprocess.run(
                        [py, "-m", "pip", "install", f"llama-cpp-python=={ver}", "--prefer-binary", "--force-reinstall"],
                        capture_output=True, text=True, timeout=600, env=env,
                    )
                    log_lines.append(f"try {ver} code={r.returncode}")
                    if r.returncode == 0:
                        t2 = subprocess.run([py, "-c", "from llama_cpp import Llama; print('ok')"], capture_output=True, text=True, timeout=60)
                        if t2.returncode == 0:
                            ok = True
                            log_lines.append(f"SUCCESS {ver}")
                            break
                except Exception as e:
                    log_lines.append(f"{ver}: {e}")
            msg = "\n".join(log_lines[-12:])
            def done():
                if ok:
                    messagebox.showinfo("تعمیر Win7", "نصب انجام شد. برنامه را کامل ببندید و دوباره باز کنید.\nctx=1024 و GPU=0\n\n" + msg)
                else:
                    messagebox.showerror(
                        "تعمیر Win7",
                        "wheel سازگار پیدا نشد.\n"
                        "علت رایج: llama.dll برای ویندوز ۸+ لینک شده (WinError 127 / SetThreadInformation).\n"
                        "پیشنهاد: لود مدل روی ویندوز ۱۰/۱۱؛ ابزارها و OSINT روی Win7 بدون مدل قابل استفاده است.\n\n" + msg
                    )
                self.set_status("تعمیر Win7 تمام شد")
            self.after(0, done)
        threading.Thread(target=work, daemon=True).start()

    def _server_status(self):
        import subprocess
        server = ROOT / "bin" / "llama-server.exe"
        lines = [
            f"llama-server.exe: {'موجود' if server.exists() else 'نیست'}",
            f"مسیر: {server}",
            "",
            "چت Hub از llama-cpp-python داخل‌پردازه‌ای استفاده می‌کند.",
            "llama-server برای API جدا / چند کلاینت اختیاری است.",
        ]
        if server.exists():
            try:
                lines.append(f"حجم: {server.stat().st_size / (1024*1024):.1f} MB")
            except OSError:
                pass
        # offer start if model loaded and server exists
        if not server.exists():
            messagebox.showinfo("Server", "\n".join(lines))
            return
        model = self.engine.model_path
        choice = messagebox.askyesnocancel(
            "llama-server",
            "\n".join(lines)
            + "\n\nYes = شروع سرور با مدل فعلی (اگر لود شده)"
            + "\nNo = فقط وضعیت"
            + "\nCancel = بستن",
        )
        if choice is True:
            if not model:
                messagebox.showwarning("Server", "اول یک مدل لود کنید.")
                return
            try:
                # start detached
                ngl = _safe_int(self.ngl_var.get() if hasattr(self, "ngl_var") else 0, 0, -1, 999)
                args = [str(server), "-m", str(model), "--port", "8080",
                        "-c", str(_safe_int(self.ctx_var.get() if hasattr(self, "ctx_var") else 4096, 4096, 512, 131072)),
                        "-ngl", str(ngl)]
                kwargs = {"cwd": str(ROOT)}
                if hasattr(subprocess, "CREATE_NEW_CONSOLE"):
                    kwargs["creationflags"] = subprocess.CREATE_NEW_CONSOLE
                subprocess.Popen(args, **kwargs)
                self.set_status("llama-server شروع شد روی :8080")
                messagebox.showinfo("Server", "شروع شد:\n" + " ".join(args) + "\n\nhttp://127.0.0.1:8080")
            except Exception as e:
                messagebox.showerror("Server", str(e))
        elif choice is False:
            messagebox.showinfo("Server", "\n".join(lines))



    # _build_about_page -> ui.pages.HubPagesMixin

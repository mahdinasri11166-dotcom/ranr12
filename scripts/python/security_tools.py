"""
security_tools.py — UI امنیت / toolbox / redteam (جدا از Hub)
Team:  · 
"""
from __future__ import annotations

import json
import threading
from datetime import datetime
import webbrowser
from pathlib import Path
from typing import Any

try:
    import customtkinter as ctk
    _HAS_CTK = True
except Exception:
    ctk = None  # type: ignore
    _HAS_CTK = False

try:
    from tkinter import messagebox
except Exception:
    messagebox = None  # type: ignore

from agent_tools import execute_tool
from config_loader import ROOT

# Filled by app_hub.bind via bind_ui()
UI: dict = {}
ui_font = None



class ApprovalDialog(ctk.CTkToplevel if _HAS_CTK else object):
    def __init__(self, master, tool_name: str, arguments: dict, require_yes: bool = True):
        super().__init__(master)
        self.result = False
        self.title("تأیید ابزار")
        self.geometry("480x320")
        self.transient(master)
        self.grab_set()
        ctk.CTkLabel(self, text=f"اجرای ابزار: {tool_name}", font=ui_font(16, "bold")).pack(pady=10)
        box = ctk.CTkTextbox(self, height=160)
        box.pack(fill="both", expand=True, padx=12, pady=6)
        box.insert("1.0", json.dumps(arguments, ensure_ascii=False, indent=2))
        box.configure(state="disabled")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(pady=10)
        ctk.CTkButton(row, text="رد", fg_color="#555", command=self._no).pack(side="left", padx=8)
        ctk.CTkButton(row, text="تأیید", fg_color=UI["accent"], command=self._ok).pack(side="left", padx=8)

    def _ok(self):
        self.result = True
        self.destroy()

    def _no(self):
        self.result = False
        self.destroy()







class SecurityToolsMixin:
    """Toolbox پیشرفته: لینک دانلود، نصب، راهنما، فیلتر گروه، لاگ نصب، وضعیت پیشرفته."""

    # ---------- صفحه نصب ابزار (پیشرفته) ----------
    def _build_toolbox_page(self):
        fr = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["toolbox"] = fr
        fr.grid_columnconfigure(0, weight=1)
        fr.grid_rowconfigure(3, weight=1)

        # --- هدر ---
        head = ctk.CTkFrame(fr, fg_color=UI["card"], corner_radius=14)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        head.grid_columnconfigure(0, weight=1)

        title_row = ctk.CTkFrame(head, fg_color="transparent")
        title_row.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        ctk.CTkLabel(title_row, text="🧰  مرکز نصب و مدیریت ابزار", font=ui_font(18, "bold")).pack(side="left")
        ctk.CTkLabel(
            title_row,
            text="دانلود · نصب · لینک · راهنمای استفاده",
            text_color=UI["muted"], font=ui_font(12),
        ).pack(side="left", padx=10)

        btn_row = ctk.CTkFrame(head, fg_color="transparent")
        btn_row.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))

        def _btn(text, cmd, accent=False, width=108, color=None):
            kw = dict(width=width, height=30, command=cmd, font=ui_font(12))
            if accent:
                kw.update(fg_color=UI["accent"], text_color="#0a0a0a", hover_color="#d4ff6a")
            elif color:
                kw.update(fg_color=color)
            else:
                kw.update(fg_color=UI["panel"])
            return ctk.CTkButton(btn_row, text=text, **kw)

        _btn("تازه‌سازی", self._toolbox_refresh, width=90).pack(side="right", padx=3)
        _btn("پیش‌نیازها", self._toolbox_check_prereqs, width=90).pack(side="right", padx=3)
        _btn("نصب خودکار", self._auto_install_scanners, accent=True, width=100).pack(side="right", padx=3)
        _btn("وضعیت پیشرفته", self._show_extended_security_status, color="#1e3a5f", width=110).pack(side="right", padx=3)
        _btn("پوشه tools", self._toolbox_open_tools_root, width=95).pack(side="right", padx=3)
        _btn("موبایل bootstrap", self._toolbox_bootstrap_mobile, color="#3b0764", width=120).pack(side="right", padx=3)

        # --- نوار آمار ---
        self.toolbox_stats = ctk.CTkFrame(fr, fg_color=UI.get("panel2", UI["panel"]), corner_radius=10, height=36)
        self.toolbox_stats.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        self.toolbox_stats_lbl = ctk.CTkLabel(
            self.toolbox_stats, text="در حال بارگذاری…", font=ui_font(12), text_color=UI["muted"],
        )
        self.toolbox_stats_lbl.pack(side="left", padx=14, pady=6)
        self.toolbox_missing_lbl = ctk.CTkLabel(
            self.toolbox_stats, text="", font=ui_font(11), text_color="#fbbf24",
        )
        self.toolbox_missing_lbl.pack(side="right", padx=14, pady=6)

        # --- فیلتر گروه + جستجو ---
        filt = ctk.CTkFrame(fr, fg_color="transparent")
        filt.grid(row=2, column=0, sticky="ew", pady=(0, 4))
        filt.grid_columnconfigure(1, weight=1)

        self._toolbox_group = ctk.StringVar(value="all")
        groups = [
            ("all", "همه"),
            ("scanner", "اسکنر"),
            ("mobile", "موبایل"),
            ("fuzzer", "فازی"),
            ("re", "ریورس"),
            ("lab", "آزمایشگاه"),
            ("missing", "نصب‌نشده"),
            ("installed", "نصب‌شده"),
        ]
        chip_fr = ctk.CTkFrame(filt, fg_color="transparent")
        chip_fr.grid(row=0, column=0, sticky="w")
        self._toolbox_chips = {}
        for gid, glabel in groups:
            b = ctk.CTkButton(
                chip_fr, text=glabel, width=72, height=28, font=ui_font(11),
                fg_color=UI["accent"] if gid == "all" else UI["panel"],
                text_color="#0a0a0a" if gid == "all" else None,
                command=lambda g=gid: self._toolbox_set_group(g),
            )
            b.pack(side="left", padx=2)
            self._toolbox_chips[gid] = b

        self.toolbox_filter = ctk.CTkEntry(
            filt, height=30, placeholder_text="جستجو: apktool, jadx, nuclei, ghostpack…",
            font=ui_font(12),
        )
        self.toolbox_filter.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self.toolbox_filter.bind("<KeyRelease>", lambda e: self._toolbox_refresh())

        # --- لیست + لاگ کنار هم ---
        body = ctk.CTkFrame(fr, fg_color="transparent")
        body.grid(row=3, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self.toolbox_list = ctk.CTkScrollableFrame(body, fg_color="transparent")
        self.toolbox_list.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        # پنل کناری: لاگ نصب + راهنما
        side = ctk.CTkFrame(body, fg_color=UI["card"], corner_radius=12)
        side.grid(row=0, column=1, sticky="nsew")
        side.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(side, text="📋 لاگ نصب / وضعیت", font=ui_font(13, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        self.toolbox_log = ctk.CTkTextbox(side, height=180, font=ui_font(11), wrap="word")
        self.toolbox_log.pack(fill="both", expand=True, padx=10, pady=4)
        self.toolbox_log.insert("1.0", "آماده.\nابزاری را نصب کنید یا «وضعیت پیشرفته» را بزنید.\n")
        self.toolbox_log.configure(state="disabled")

        ctk.CTkLabel(side, text="💡 راهنمای سریع", font=ui_font(12, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        tips = (
            "• لینک آبی = باز شدن صفحه دانلود\n"
            "• «افزودن/نصب» = تلاش خودکار یا دستی\n"
            "• بعد از نصب از چت بگویید:\n"
            "  «با jadx این apk را باز کن»\n"
            "• فقط برای محیط آزمایشگاه مجاز"
        )
        ctk.CTkLabel(side, text=tips, font=ui_font(11), text_color=UI["muted"], justify="left", anchor="w").pack(
            anchor="w", padx=12, pady=(0, 10)
        )

        self.toolbox_status = ctk.CTkLabel(fr, text="", text_color=UI["muted"], font=ui_font(11))
        self.toolbox_status.grid(row=4, column=0, sticky="w", pady=4)

        self._toolbox_installing = False
        self.after(350, self._toolbox_refresh)

    # ---------- helpers ----------
    def _toolbox_log_msg(self, msg: str):
        try:
            self.toolbox_log.configure(state="normal")
            ts = datetime.now().strftime("%H:%M:%S")
            self.toolbox_log.insert("end", f"[{ts}] {msg}\n")
            self.toolbox_log.see("end")
            self.toolbox_log.configure(state="disabled")
        except Exception:
            pass

    def _toolbox_set_group(self, gid: str):
        self._toolbox_group.set(gid)
        for k, b in (self._toolbox_chips or {}).items():
            if k == gid:
                b.configure(fg_color=UI["accent"], text_color="#0a0a0a")
            else:
                b.configure(fg_color=UI["panel"], text_color=("gray90", "gray10"))
        self._toolbox_refresh()

    def _toolbox_open_tools_root(self):
        try:
            d = ROOT / "tools"
            d.mkdir(parents=True, exist_ok=True)
            self._toolbox_open_path(str(d))
            self._toolbox_log_msg(f"باز شد: {d}")
        except Exception as e:
            messagebox.showerror("tools", str(e))

    def _toolbox_bootstrap_mobile(self):
        if not messagebox.askyesno(
            "Bootstrap موبایل",
            "نصب frida-tools + راهنمای apktool/jadx؟\n(نیاز به تأیید و اینترنت)",
        ):
            return
        self._toolbox_log_msg("شروع bootstrap_mobile_tools…")
        self.set_status("bootstrap موبایل…")

        def work():
            try:
                res = execute_tool("bootstrap_mobile_tools", {"confirm": True})
            except Exception as e:
                res = {"ok": False, "error": str(e)}

            def done():
                self._toolbox_log_msg(json.dumps(res, ensure_ascii=False)[:500])
                messagebox.showinfo("Bootstrap موبایل", json.dumps(res, ensure_ascii=False, indent=2)[:2500])
                self._toolbox_refresh()
                self.set_status("bootstrap موبایل تمام شد")
            self.after(0, done)

        threading.Thread(target=work, daemon=True).start()

    def _toolbox_catalog(self) -> list[dict]:
        rows: list[dict] = []
        have_ids: set[str] = set()

        try:
            scan = execute_tool("tools_scan", {}) or {}
            tools = scan.get("tools") or {}
            for tid, info in tools.items():
                dl = info.get("download")
                if isinstance(dl, dict):
                    dl = dl.get("download") or dl.get("manual") or ""
                rows.append({
                    "id": tid,
                    "title": info.get("title") or tid,
                    "available": bool(info.get("available")),
                    "path": info.get("path"),
                    "auto": bool(info.get("auto")),
                    "download": dl or info.get("manual") or "",
                    "manual": info.get("manual") or "",
                    "group": "scanner",
                    "desc": info.get("desc") or info.get("manual") or "",
                })
                have_ids.add(tid)
        except Exception as e:
            rows.append({
                "id": "_err", "title": f"خطای scan: {e}", "available": False,
                "auto": False, "group": "error", "desc": str(e), "download": "",
            })

        lab = [
            ("ffuf", "ffuf", "https://github.com/ffuf/ffuf/releases", "فازر وب سریع و دقیق", "scanner", True),
            ("nuclei", "Nuclei", "https://github.com/projectdiscovery/nuclei/releases", "اسکنر آسیب‌پذیری با تمپلیت", "scanner", True),
            ("amass", "Amass", "https://github.com/owasp-amass/amass/releases", "جمع‌آوری و کشف ساب‌دامین", "scanner", True),
            ("nmap", "Nmap", "https://nmap.org/download.html", "اسکن پورت، سرویس و OS", "scanner", False),
            ("sqlmap", "SQLMap", "https://github.com/sqlmapproject/sqlmap", "تست تزریق SQL", "scanner", True),
            ("nikto", "Nikto", "https://github.com/sullo/nikto", "اسکنر وب‌سرور", "scanner", True),
            ("zap", "OWASP ZAP", "https://www.zaproxy.org/download/", "پروکسی و اسکنر وب", "scanner", False),
            ("burp", "Burp Suite", "https://portswigger.net/burp/communitydownload", "پروکسی حرفه‌ای تست وب", "scanner", False),
            ("apktool", "Apktool", "https://github.com/iBotPeaches/Apktool/releases", "دی‌کامپایل و ری‌بیلد APK", "mobile", True),
            ("jadx", "JADX", "https://github.com/skylot/jadx/releases", "دی‌کامپایلر جاوا/اندروید (GUI+CLI)", "mobile", True),
            ("drozer", "Drozer", "https://github.com/WithSecureLabs/drozer", "تست امنیت اندروید", "mobile", True),
            ("frida", "Frida", "https://github.com/frida/frida/releases", "Hook داینامیک موبایل/دسکتاپ", "mobile", True),
            ("mobsf", "MobSF", "https://github.com/MobSF/Mobile-Security-Framework-MobSF", "تحلیل استاتیک و داینامیک APK", "mobile", False),
            ("iospy", "IoSpy", "", "ابزار iOS — نصب دستی", "mobile", False),
            ("ioattack", "IoAttack", "", "ابزار iOS — نصب دستی", "mobile", False),
            ("honggfuzz", "Honggfuzz", "https://github.com/google/honggfuzz", "فازر قدرتمند چندپلتفرمه", "fuzzer", False),
            ("winafl", "WinAFL", "https://github.com/googleprojectzero/winafl", "فازینگ باینری ویندوز", "fuzzer", False),
            ("aflpp", "AFL++", "https://github.com/AFLplusplus/AFLplusplus", "فازینگ Native مدرن", "fuzzer", False),
            ("libfuzzer", "libFuzzer", "https://llvm.org/docs/LibFuzzer.html", "Fuzz با clang/LLVM", "fuzzer", False),
            ("syzkaller", "Syzkaller", "https://github.com/google/syzkaller", "فازینگ کرنل", "fuzzer", False),
            ("ghidra", "Ghidra", "https://github.com/NationalSecurityAgency/Ghidra/releases", "ریورس‌انجینری NSA", "re", False),
            ("radare2", "Radare2", "https://github.com/radareorg/radare2", "تحلیل باینری CLI", "re", False),
            ("mimikatz", "Mimikatz", "https://github.com/gentilkiwi/mimikatz", "فقط آزمایشگاه مجاز", "lab", False),
            ("ghostpack", "GhostPack", "https://github.com/GhostPack", "Rubeus / Seatbelt و …", "lab", False),
            ("netexec", "NetExec (nxc)", "https://github.com/Pennyw0rth/NetExec", "تست شبکه و Active Directory", "lab", True),
            ("bloodhound", "BloodHound", "https://github.com/SpecterOps/BloodHound", "تحلیل مسیر حمله AD", "lab", False),
            ("searchsploit", "SearchSploit", "https://gitlab.com/exploit-database/exploitdb", "جستجوی اکسپلویت", "lab", False),
            ("empire", "Empire", "https://github.com/BC-SECURITY/Empire", "پست‌اکسپلویت — فقط آزمایشگاه", "lab", False),
            ("beef", "BeEF", "https://github.com/beefproject/beef", "Browser Exploitation Framework", "lab", False),
        ]

        for tid, title, url, desc, group, auto in lab:
            if tid in have_ids:
                for r in rows:
                    if r["id"] == tid:
                        if not r.get("download") and url:
                            r["download"] = url
                        if not r.get("desc"):
                            r["desc"] = desc
                        r["group"] = r.get("group") or group
                        if auto:
                            r["auto"] = True
                        break
                continue
            rows.append({
                "id": tid, "title": title, "available": False, "path": None,
                "auto": auto, "download": url, "manual": desc, "group": group, "desc": desc,
            })

        group_order = {"scanner": 0, "mobile": 1, "fuzzer": 2, "re": 3, "lab": 4, "error": 9}
        rows.sort(key=lambda r: (
            0 if r.get("available") else 1,
            group_order.get(r.get("group") or "", 9),
            (r.get("title") or "").lower(),
        ))
        return rows

    def _toolbox_refresh(self):
        if not hasattr(self, "toolbox_list"):
            return
        for w in self.toolbox_list.winfo_children():
            w.destroy()

        q = ""
        try:
            q = (self.toolbox_filter.get() or "").strip().lower()
        except Exception:
            pass
        group = "all"
        try:
            group = self._toolbox_group.get() or "all"
        except Exception:
            pass

        rows = self._toolbox_catalog()
        total = len(rows)
        ok_n = sum(1 for r in rows if r.get("available"))

        # فیلتر گروه
        if group == "missing":
            rows = [r for r in rows if not r.get("available")]
        elif group == "installed":
            rows = [r for r in rows if r.get("available")]
        elif group != "all":
            rows = [r for r in rows if (r.get("group") or "") == group]

        if q:
            rows = [
                r for r in rows
                if q in (r.get("title") or "").lower()
                or q in (r.get("id") or "").lower()
                or q in (r.get("desc") or "").lower()
                or q in (r.get("group") or "").lower()
            ]

        # آمار
        try:
            self.toolbox_stats_lbl.configure(
                text=f"✓ نصب‌شده: {ok_n}   ·   مجموع: {total}   ·   نمایش: {len(rows)}"
            )
            missing_critical = [
                r["title"] for r in self._toolbox_catalog()
                if not r.get("available") and r.get("id") in (
                    "ffuf", "nuclei", "apktool", "jadx", "frida", "nmap"
                )
            ]
            if missing_critical:
                self.toolbox_missing_lbl.configure(
                    text="پیشنهادی نصب‌نشده: " + "، ".join(missing_critical[:6])
                )
            else:
                self.toolbox_missing_lbl.configure(text="ابزارهای کلیدی آماده‌اند ✓")
        except Exception:
            pass

        try:
            self.toolbox_status.configure(
                text="بعد از نصب از چت یا مرکز ابزار استفاده کنید · فقط محیط مجاز/آزمایشگاه"
            )
        except Exception:
            pass

        group_labels = {
            "scanner": "اسکنر و وب",
            "mobile": "موبایل و ریورس",
            "fuzzer": "فازی و باینری",
            "re": "ریورس‌انجینری",
            "lab": "آزمایشگاه",
            "error": "خطا",
        }
        last_group = None

        for r in rows:
            g = r.get("group") or "lab"
            if g != last_group and group in ("all", "missing", "installed"):
                last_group = g
                ctk.CTkLabel(
                    self.toolbox_list,
                    text=group_labels.get(g, g),
                    font=ui_font(12, "bold"),
                    text_color=UI.get("accent2", "#38bdf8"),
                    anchor="w",
                ).pack(fill="x", padx=6, pady=(10, 2))

            card = ctk.CTkFrame(
                self.toolbox_list, fg_color=UI["card"], corner_radius=12,
                border_width=1,
                border_color=UI["accent"] if r.get("available") else UI["border"],
            )
            card.pack(fill="x", padx=3, pady=3)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", fill="x", expand=True, padx=10, pady=7)

            # عنوان + badge
            title_row = ctk.CTkFrame(left, fg_color="transparent")
            title_row.pack(fill="x", anchor="w")
            ctk.CTkLabel(
                title_row, text=f"{r.get('title')}",
                font=ui_font(13, "bold"), anchor="w",
            ).pack(side="left")
            ctk.CTkLabel(
                title_row, text=f"  {r.get('id')}",
                font=ui_font(10), text_color=UI["muted"],
            ).pack(side="left")

            if r.get("auto"):
                badge = ctk.CTkLabel(
                    title_row, text=" خودکار ", font=ui_font(10),
                    fg_color="#14532d", text_color="#86efac", corner_radius=4,
                )
                badge.pack(side="left", padx=6)

            status = "✓ موجود" if r.get("available") else "✗ نیست"
            color = UI["accent"] if r.get("available") else "#f87171"
            ctk.CTkLabel(title_row, text=f"  {status}", text_color=color, font=ui_font(11, "bold")).pack(side="left")

            desc = (r.get("desc") or r.get("manual") or "").strip()
            if desc:
                ctk.CTkLabel(
                    left, text=desc[:110], text_color=UI["muted"], font=ui_font(10), anchor="w",
                ).pack(anchor="w", pady=(1, 0))

            dl = (r.get("download") or "").strip()
            if dl and str(dl).startswith("http"):
                link_row = ctk.CTkFrame(left, fg_color="transparent")
                link_row.pack(fill="x", anchor="w", pady=(2, 0))
                ctk.CTkButton(
                    link_row,
                    text="🔗 " + (dl[:58] + "…" if len(dl) > 58 else dl),
                    height=22, fg_color="transparent",
                    text_color="#60a5fa", hover_color=UI["panel"],
                    font=ui_font(10), anchor="w",
                    command=lambda u=dl: self._toolbox_open_url(u),
                ).pack(side="left")
                ctk.CTkButton(
                    link_row, text="کپی", width=42, height=22, fg_color=UI["panel"],
                    font=ui_font(10),
                    command=lambda u=dl: self._toolbox_copy_link(u),
                ).pack(side="left", padx=4)
            elif r.get("path"):
                ctk.CTkLabel(
                    left, text=f"📁 {str(r.get('path'))[:80]}",
                    text_color=UI["muted"], font=ui_font(10), anchor="w",
                ).pack(anchor="w")

            # دکمه‌ها
            btns = ctk.CTkFrame(card, fg_color="transparent")
            btns.pack(side="right", padx=8, pady=6)

            if r.get("available"):
                ctk.CTkButton(
                    btns, text="پوشه", width=64, height=28, fg_color=UI["panel"],
                    command=lambda p=r.get("path"): self._toolbox_open_path(p),
                ).pack(side="left", padx=2)
                ctk.CTkButton(
                    btns, text="استفاده", width=70, height=28, fg_color="#1e3a5f",
                    command=lambda item=r: self._toolbox_show_usage(item),
                ).pack(side="left", padx=2)
            else:
                ctk.CTkButton(
                    btns, text="نصب", width=64, height=28,
                    fg_color=UI["accent"], text_color="#0a0a0a",
                    command=lambda item=r: self._toolbox_install_one(item),
                ).pack(side="left", padx=2)
                if dl and str(dl).startswith("http"):
                    ctk.CTkButton(
                        btns, text="دانلود", width=64, height=28, fg_color=UI["panel"],
                        command=lambda u=dl: self._toolbox_open_url(u),
                    ).pack(side="left", padx=2)
                ctk.CTkButton(
                    btns, text="؟", width=32, height=28, fg_color="#334155",
                    command=lambda item=r: self._toolbox_show_usage(item),
                ).pack(side="left", padx=2)

    def _toolbox_copy_link(self, url: str):
        try:
            self.clipboard_clear()
            self.clipboard_append(url)
            self._toolbox_log_msg(f"لینک کپی شد: {url[:80]}")
            self.set_status("لینک در کلیپ‌بورد کپی شد")
        except Exception as e:
            # fallback
            try:
                self.master.clipboard_clear()
                self.master.clipboard_append(url)
            except Exception:
                messagebox.showinfo("لینک", url)

    def _toolbox_show_usage(self, item: dict):
        tid = item.get("id") or ""
        title = item.get("title") or tid
        dl = item.get("download") or ""
        manual = item.get("manual") or item.get("desc") or ""
        avail = item.get("available")

        examples = {
            "apktool": "apktool d app.apk   یا در چت: با apktool این apk را باز کن",
            "jadx": "jadx -d out app.apk   یا: jadx این فایل را دی‌کامپایل کن",
            "drozer": "drozer console connect   /  drozer list",
            "honggfuzz": "honggfuzz -i in -o out -- /path/target @@",
            "ghostpack": "در چت: ghostpack Rubeus   یا Seatbelt",
            "frida": "frida --version   /  frida -U -f com.app",
            "winafl": "هدف exe + پوشه in/out را مشخص کنید",
            "nuclei": "nuclei -u https://target",
            "ffuf": "ffuf -u https://target/FUZZ -w wordlist.txt",
            "nmap": "nmap -sV target",
            "sqlmap": "sqlmap -u \"https://target/x?id=1\"",
            "netexec": "nxc smb 192.168.1.0/24",
        }

        lines = [
            f"🛠  {title}  ({tid})",
            f"وضعیت: {'✓ نصب‌شده' if avail else '✗ نصب نشده'}",
            f"گروه: {item.get('group') or '-'}",
            "",
        ]
        if dl and str(dl).startswith("http"):
            lines += [f"لینک دانلود:\n{dl}", ""]
        if manual:
            lines += [f"توضیح:\n{manual}", ""]
        lines.append("نحوه استفاده:")
        lines.append("• از چت با زبان فارسی/انگلیسی دستور بدهید")
        lines.append("• یا از «مرکز ابزار» ابزار را اجرا کنید")
        if tid in examples:
            lines += ["", "نمونه:", f"  {examples[tid]}"]
        if not avail:
            lines += [
                "",
                "نصب:",
                "۱) دکمه نصب یا دانلود را بزنید",
                f"۲) فایل را در tools\\{tid}\\ قرار دهید",
                "۳) تازه‌سازی کنید",
            ]

        messagebox.showinfo(f"راهنما · {title}", "\n".join(lines)[:3800])
        self._toolbox_log_msg(f"راهنما باز شد: {tid}")

    def _toolbox_open_path(self, path: str | None):
        import os, subprocess
        if not path:
            try:
                path = str(ROOT / "tools")
            except Exception:
                return
        p = Path(path)
        d = p if p.is_dir() else p.parent
        try:
            d.mkdir(parents=True, exist_ok=True)
            if hasattr(os, "startfile"):
                os.startfile(str(d))
            else:
                subprocess.Popen(["xdg-open", str(d)])
        except Exception as e:
            messagebox.showerror("پوشه", str(e))

    def _toolbox_open_url(self, url: str | None):
        if not url:
            return
        if not str(url).startswith("http"):
            messagebox.showinfo("راهنما", str(url)[:800])
            return
        try:
            webbrowser.open(str(url))
            self._toolbox_log_msg(f"باز شد در مرورگر: {url[:90]}")
        except Exception as e:
            messagebox.showerror("لینک", str(e))

    def _toolbox_install_one(self, item: dict):
        if getattr(self, "_toolbox_installing", False):
            messagebox.showinfo("نصب", "یک نصب در حال اجراست. صبر کنید.")
            return

        tid = item.get("id") or ""
        title = item.get("title") or tid
        auto_ids = (
            "ffuf", "nuclei", "amass", "sqlmap", "nikto", "frida",
            "netexec", "apktool", "jadx", "drozer",
        )
        is_auto = bool(item.get("auto") or tid in auto_ids)

        if is_auto:
            if not messagebox.askyesno(
                "نصب خودکار",
                f"«{title}» به‌صورت خودکار دانلود/نصب شود؟\n\nدر صورت نیاز لینک رسمی هم پیشنهاد می‌شود.",
            ):
                return
            self._toolbox_installing = True
            self._toolbox_log_msg(f"شروع نصب خودکار: {title} ({tid})")
            self.set_status(f"نصب {title}…")

            def work():
                try:
                    res = execute_tool("tools_install_one", {"tool_id": tid, "confirm": True})
                    if not res.get("ok") and tid in ("apktool", "jadx", "drozer", "frida"):
                        res2 = execute_tool("bootstrap_mobile_tools", {"confirm": True})
                        res = {"install": res, "mobile_bootstrap": res2}
                except Exception as e:
                    res = {"ok": False, "error": str(e)}

                def done():
                    self._toolbox_installing = False
                    ok = bool(res.get("ok")) if isinstance(res, dict) else False
                    self._toolbox_log_msg(
                        f"{'✓ موفق' if ok else '✗ نتیجه'}: {json.dumps(res, ensure_ascii=False)[:400]}"
                    )
                    messagebox.showinfo("نتیجه نصب", json.dumps(res, ensure_ascii=False, indent=2)[:2800])
                    self._toolbox_refresh()
                    self.set_status(f"نصب {title} تمام شد")
                    dl = item.get("download")
                    if dl and str(dl).startswith("http"):
                        if messagebox.askyesno("لینک", "صفحه دانلود رسمی هم باز شود؟"):
                            self._toolbox_open_url(dl)
                self.after(0, done)

            threading.Thread(target=work, daemon=True).start()
            return

        # دستی
        msg = (
            f"«{title}» نصب کاملاً خودکار ندارد.\n\n"
            f"۱) لینک دانلود در مرورگر باز می‌شود\n"
            f"۲) فایل را در  tools\\{tid}\\  بگذارید\n"
            f"۳) تازه‌سازی را بزنید\n\n"
            f"بعداً از چت یا دکمه «استفاده» کمک بگیرید."
        )
        if messagebox.askyesno("افزودن دستی", msg):
            self._toolbox_log_msg(f"نصب دستی: {title} → tools\\{tid}")
            self._toolbox_open_url(item.get("download"))
            try:
                d = ROOT / "tools" / tid
                d.mkdir(parents=True, exist_ok=True)
                self._toolbox_open_path(str(d))
            except Exception:
                pass
            self.set_status(f"پوشه tools\\{tid} آماده است")

    def _toolbox_check_prereqs(self):
        self._toolbox_log_msg("بررسی پیش‌نیازها…")
        self.set_status("بررسی پیش‌نیازها…")

        def work():
            try:
                res = execute_tool("check_prereqs", {})
            except Exception as e:
                res = {"ok": False, "error": str(e)}

            def done():
                self._toolbox_log_msg(json.dumps(res, ensure_ascii=False)[:500])
                messagebox.showinfo("پیش‌نیازها", json.dumps(res, ensure_ascii=False, indent=2)[:4000])
                self._toolbox_refresh()
                self.set_status("بررسی پیش‌نیاز تمام شد")
            self.after(0, done)

        threading.Thread(target=work, daemon=True).start()

    def _auto_install_scanners(self):
        if getattr(self, "_toolbox_installing", False):
            messagebox.showinfo("نصب", "نصب دیگری در جریان است.")
            return
        if not messagebox.askyesno("نصب خودکار", "ابزارهای خودکار (ffuf, nuclei, apktool, …) نصب شوند؟"):
            return
        self._toolbox_installing = True
        self._toolbox_log_msg("شروع tools_auto_install…")
        self.set_status("نصب خودکار اسکنرها…")

        def work():
            try:
                res = execute_tool("tools_auto_install", {"confirm": True})
            except Exception as e:
                res = {"ok": False, "error": str(e)}

            def done():
                self._toolbox_installing = False
                self._toolbox_log_msg(json.dumps(res, ensure_ascii=False)[:500])
                messagebox.showinfo("نصب خودکار", json.dumps(res, ensure_ascii=False, indent=2)[:3000])
                self._toolbox_refresh()
                self.set_status("نصب خودکار تمام شد")
            self.after(0, done)

        threading.Thread(target=work, daemon=True).start()

    # ---------- وضعیت‌ها ----------
    def _show_security_status(self):
        try:
            res = execute_tool("security_suite_status", {})
            try:
                res2 = execute_tool("pentest_list_tools", {})
                res["pentest"] = res2
            except Exception:
                pass
            messagebox.showinfo("وضعیت ابزارهای امنیتی", json.dumps(res, ensure_ascii=False, indent=2)[:3500])
        except Exception as e:
            messagebox.showerror("امنیت", str(e))

    def _show_redteam_status(self):
        try:
            res = execute_tool("redteam_lab_status", {})
            messagebox.showinfo("آزمایشگاه", json.dumps(res, ensure_ascii=False, indent=2)[:3500])
        except Exception as e:
            messagebox.showerror("آزمایشگاه", str(e))

    def _show_extended_security_status(self):
        self._toolbox_log_msg("extended_security_status…")
        try:
            res = execute_tool("extended_security_status", {})
            messagebox.showinfo(
                "ابزارهای پیشرفته (فازی / موبایل / GhostPack / …)",
                json.dumps(res, ensure_ascii=False, indent=2)[:4200],
            )
            self._toolbox_log_msg("وضعیت پیشرفته دریافت شد")
        except Exception as e:
            try:
                from extended_security_tools import extended_security_status
                res = extended_security_status()
                messagebox.showinfo("ابزارهای پیشرفته", json.dumps(res, ensure_ascii=False, indent=2)[:4200])
            except Exception as e2:
                messagebox.showerror("پیشرفته", f"{e}\n{e2}")

    def _show_zero_day_status(self):
        try:
            from zero_day_tools import zero_day_status
            res = zero_day_status()
            lines = []
            for it in res.get("tools") or []:
                st = "OK" if it.get("present") else ("?" if it.get("present") is None else "—")
                lines.append(f"{st}  {it.get('name')}  ({it.get('platform')})  {it.get('path') or ''}")
            messagebox.showinfo("Zero-day / Fuzz tools", "\n".join(lines)[:3500] if lines else "خالی")
        except Exception as e:
            messagebox.showerror("Zero-day", str(e))


def bind_ui(ui_dict: dict, font_fn) -> None:
    global UI, ui_font
    UI = ui_dict
    ui_font = font_fn

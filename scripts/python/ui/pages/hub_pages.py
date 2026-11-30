# -*- coding: utf-8 -*-
"""Page builders moved out of app_hub for modularity."""
from __future__ import annotations

class HubPagesMixin:

    def _build_tools_hub_page(self):
        """یک صفحهٔ مرکزی به‌جای ده‌ها آیتم پراکنده در منو."""
        fr = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["tools"] = fr
        fr.grid_columnconfigure(0, weight=1)
        fr.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(fr, fg_color=UI["card"], corner_radius=16)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(head, text="مرکز ابزار", font=ui_font(20, "bold")).pack(side="left", padx=18, pady=14)
        ctk.CTkLabel(
            head,
            text="ابزارهای پیشرفته — منوی کناری ساده مانده است",
            text_color=UI["muted"],
            font=ui_font(12),
        ).pack(side="left", padx=8)
        self._tools_filter = ctk.CTkEntry(head, width=180, height=32, placeholder_text="جستجوی ابزار…", font=ui_font(12))
        self._tools_filter.pack(side="right", padx=14, pady=12)
        self._tools_filter.bind("<KeyRelease>", lambda e: self._filter_tools_cards())

        body = ctk.CTkScrollableFrame(fr, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure((0, 1, 2), weight=1)

        cards = [
            ("ایجنت هوشمند", "اجرای خودکار ابزار با دستور فارسی", "agent", UI["accent"]),
            ("ترمینال", "دستورات سریع و شل سبک", "term", UI["accent2"]),
            ("OSINT", "بررسی دامنه، وب و منابع عمومی", "osint", "#38bdf8"),
            ("دانش / RAG", "جستجو در کتاب‌ها و knowledge", "rag", "#a78bfa"),
            ("Git", "وضعیت و عملیات مخزن", "git", "#fb923c"),
            ("پلاگین‌ها", "ابزارهای سفارشی workspace", "plugins", "#f472b6"),
            ("Doctor", "عیب‌یابی نصب و وابستگی‌ها", "doctor", "#94a3b8"),
            ("امنیت / اسکن", "وضعیت Nmap، Nuclei، ffuf و …", "secstatus", "#ef4444"),
            ("نصب اسکنرها", "دانلود خودکار ابزارهای متن‌باز", "secinstall", "#f97316"),
            ("نصب ابزار (لیست)", "لینک دانلود · نصب · راهنما · فیلتر گروه", "toolbox", "#22c55e"),
            ("کش جستجو", "لیست / پاک‌سازی کش وب", "searchcache", "#38bdf8"),
            ("کش مرورگر", "Chrome/Edge/Firefox Win7–11", "browsecache", "#a78bfa"),
            ("یادگیری خودکار", "صف، دیتاست، آماده‌سازی fine-tune", "autolearn", "#f472b6"),
            ("مسیر وزن (LoRA)", "دیتاست → آموزش → GGUF", "finetune", "#e879f9"),
            ("آزمایشگاه", "BeEF، NetExec، SearchSploit، …", "redteam", "#a855f7"),
            ("API محلی", "وضعیت سرور OpenAI-compatible", "api", "#2dd4bf"),
        ]

        for i, (title, desc, key, color) in enumerate(cards):
            r, c = divmod(i, 3)
            card = ctk.CTkFrame(body, fg_color=UI["card"], corner_radius=16, border_width=1, border_color=UI["border"])
            card.grid(row=r, column=c, sticky="nsew", padx=8, pady=8)
            bar = ctk.CTkFrame(card, height=4, fg_color=color, corner_radius=0)
            bar.pack(fill="x")
            ctk.CTkLabel(card, text=title, font=ui_font(16, "bold"), anchor="w").pack(anchor="w", padx=16, pady=(14, 4))
            ctk.CTkLabel(card, text=desc, text_color=UI["muted"], font=ui_font(12), anchor="w", wraplength=220, justify="right").pack(anchor="w", padx=16, pady=(0, 12))
            ctk.CTkButton(
                card, text="باز کردن", height=34, corner_radius=10,
                fg_color=color, text_color="#0a0a0a",
                command=lambda k=key: self.show_page(k),
            ).pack(anchor="e", padx=16, pady=(0, 14))

        tip = ctk.CTkLabel(
            body,
            text="نکته: برای کارهای روزمره فقط «چت» کافی است. Agent را در چت روشن کنید و به فارسی دستور بدهید.",
            text_color=UI["muted"],
            font=ui_font(12),
        )
        tip.grid(row=4, column=0, columnspan=3, sticky="ew", padx=8, pady=16)

    def _build_home_page(self):
        fr = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["home"] = fr
        fr.grid_columnconfigure(0, weight=1)
        fr.grid_columnconfigure(1, weight=1)

        header = ctk.CTkFrame(fr, fg_color=UI["card"], corner_radius=14)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(
            header,
            text="Elf Ranr",
            font=ui_font(24, "bold"),
        ).pack(anchor="w", padx=18, pady=(14, 0))
        ctk.CTkLabel(
            header,
            text="چت هوشمند · مدل محلی · ایجنت  ·  توسعه نو",
            text_color=UI["muted"],
        ).pack(anchor="w", padx=18, pady=(4, 14))

        # quick action cards
        actions = ctk.CTkFrame(fr, fg_color="transparent")
        actions.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        for text, color, cmd in [
            ("شروع چت", UI["accent"], lambda: self.show_page("chat")),
            ("افزودن مدل", UI["accent2"], lambda: (self.show_page("models"), self._add_model())),
            ("مرکز ابزار", "#38bdf8", lambda: self.show_page("tools")),
            ("تنظیمات", "#64748b", lambda: self.show_page("settings")),
        ]:
            ctk.CTkButton(
                actions, text=text, width=150, height=42, corner_radius=10,
                fg_color=color, hover_color=color, command=cmd,
            ).pack(side="left", padx=6)

        left = ctk.CTkFrame(fr, fg_color=UI["card"], corner_radius=14)
        left.grid(row=2, column=0, sticky="nsew", padx=(0, 6), pady=6)
        right = ctk.CTkFrame(fr, fg_color=UI["card"], corner_radius=14)
        right.grid(row=2, column=1, sticky="nsew", padx=(6, 0), pady=6)
        fr.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(left, text="وضعیت سیستم", font=ui_font(15, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
        self.home_info = ctk.CTkTextbox(left, height=180, fg_color=UI["panel2"], corner_radius=10)
        self.home_info.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        ctk.CTkLabel(right, text="میانبرها و نکات", font=ui_font(15, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
        tips_txt = (
            "Ctrl+Enter   ارسال پیام\n"
            "Ctrl+N         سشن جدید\n"
            "Ctrl+S         ذخیره سشن\n"
            "Ctrl+M        صفحه مدل‌ها\n"
            "Ctrl+B         باز/بسته کشو\n\n"
            "۱) مدل .gguf را در models\\ بگذارید\n"
            "۲) از صفحه مدل‌ها Load کنید\n"
            "۳) Agent/OSINT را از چت روشن کنید"
        )
        ctk.CTkLabel(right, text=tips_txt, justify="left", text_color=UI["muted"]).pack(anchor="w", padx=14, pady=8)
        ctk.CTkButton(right, text="رفتن به تنظیمات", fg_color=UI["panel"], command=lambda: self.show_page("settings")).pack(anchor="w", padx=14, pady=8)

    def _build_sessions_page(self):
        fr = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["sessions"] = fr
        fr.grid_columnconfigure(0, weight=1)
        fr.grid_rowconfigure(2, weight=1)
        hdr = ctk.CTkFrame(fr, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(hdr, text="گفتگوها و تاریخچه", font=ui_font(18, "bold")).pack(side="right", padx=8)
        ctk.CTkButton(hdr, text="تازه‌سازی", width=90, command=lambda: self._refresh_sessions_ui(force=True)).pack(side="left", padx=4)
        ctk.CTkButton(hdr, text="گفتگوی جدید", width=100, fg_color=UI["accent"], text_color="#111",
                      command=lambda: (self._handle_slash("/new"), self.show_page("chat"))).pack(side="left", padx=4)
        ctk.CTkButton(hdr, text="پاک‌سازی اضافه", width=110, command=self._enforce_session_limit_ui).pack(side="left", padx=4)

        filt = ctk.CTkFrame(fr, fg_color="transparent")
        filt.grid(row=1, column=0, sticky="ew", pady=6)
        self.session_search = ctk.CTkEntry(filt, placeholder_text="جستجو در عنوان / موضوع / متن…", width=280)
        self.session_search.pack(side="right", padx=4)
        self.session_search.bind("<KeyRelease>", lambda e: self._schedule_session_filter())
        self.session_topic = ctk.CTkOptionMenu(filt, values=["all", "عمومی"], command=lambda _=None: self._refresh_sessions_ui(force=True))
        self.session_topic.set("all")
        self.session_topic.pack(side="right", padx=4)
        ctk.CTkLabel(filt, text="موضوع:", text_color=UI["muted"]).pack(side="right")
        self.session_topic_edit = ctk.CTkEntry(filt, placeholder_text="موضوع سشن جاری", width=140)
        self.session_topic_edit.pack(side="left", padx=4)
        ctk.CTkButton(filt, text="اعمال موضوع", width=100, command=self._apply_current_topic).pack(side="left", padx=4)

        self.sessions_list = ctk.CTkScrollableFrame(fr)
        self.sessions_list.grid(row=2, column=0, sticky="nsew", pady=8)
        self._session_filter_after = None

    def _build_about_page(self):
        fr = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["about"] = fr
        ctk.CTkLabel(fr, text="درباره ما", font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="e", pady=(8, 4))
        # Team logo — توسعه نو
        try:
            logo_path = ROOT / "assets" / "toseye_no_logo.jpg"
            if not logo_path.is_file():
                logo_path = ROOT / "assets" / "team_logo.jpg"
            if logo_path.is_file():
                from PIL import Image
                import customtkinter as ctk
                img = Image.open(logo_path)
                # square-ish display
                logo = ctk.CTkImage(light_image=img, dark_image=img, size=(160, 160))
                ctk.CTkLabel(fr, image=logo, text="").pack(pady=8)
                self._about_logo_ref = logo  # keep ref
        except Exception:
            pass
        ctk.CTkLabel(fr, text="توسعه نو", font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="center", pady=(4, 2))
        ctk.CTkLabel(fr, text="newdevelopmentir@gmail.com", text_color=UI.get("muted", "#888")).pack(anchor="center")
        about = (
            f"Elf Ranr v{APP_VERSION}\n\n"
            "رانر محلی مدل‌های GGUF برای ویندوز ۷ تا ۱۱.\n"
            "چت · ایجنت · حافظه · مسیر QLoRA/LoRA\n\n"
            "توسعه نو\n"
            "\n"
            "ایمیل: newdevelopmentir@gmail.com\n"
        )
        box = ctk.CTkTextbox(fr, height=200)
        box.pack(fill="both", expand=True, pady=8)
        box.insert("1.0", about)
        box.configure(state="disabled")
        ctk.CTkButton(fr, text="باز کردن پوشه پروژه", command=lambda: self._open_path(ROOT)).pack(anchor="e", pady=6)

    def _build_term_page(self):
        fr = ctk.CTkFrame(self.main, fg_color="#0c0c0c")
        self.pages["term"] = fr
        fr.grid_columnconfigure(0, weight=1)
        fr.grid_rowconfigure(2, weight=1)
        top = ctk.CTkFrame(fr, fg_color="#0c0c0c")
        top.grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        ctk.CTkLabel(top, text="ترمینال هوشمند  ·  دستورات سریع + چت", text_color=UI["accent"],
                     font=ui_font(14, "bold")).pack(side="left", padx=6)
        # quick command buttons (no typing)
        row1 = ctk.CTkFrame(top, fg_color="#0c0c0c")
        row1.pack(side="left", fill="x", expand=True)
        for lab, cmd in [
            ("help", "help"),
            ("ls", "ls"),
            ("pwd", "pwd"),
            ("cd ~", "cd ~"),
            ("models", "models"),
            ("clear", "clear"),
            ("status", "status"),
            ("doctor", "doctor"),
            ("whoami", "whoami"),
        ]:
            ctk.CTkButton(
                row1, text=lab, width=70, height=28,
                fg_color="#1a1a1a", text_color="#33ff33", border_width=1, border_color="#33ff33",
                command=lambda c=cmd: self._term_run_line(c),
            ).pack(side="left", padx=2, pady=1)
        self._term_btn_row2 = ctk.CTkFrame(fr, fg_color="#0c0c0c")
        self._term_btn_row2.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 4))
        for lab, cmd in [
            ("AI: سلام", "سلام، خودت را معرفی کن"),
            ("AI: کمک", "چه کارهایی می‌توانی انجام بدهی؟"),
            ("خلاصه", "گفتگوی تا اینجا را خلاصه کن"),
            ("کد Python", "یک hello world کوتاه پایتون بنویس"),
            ("OSINT؟", "ابزارهای OSINT دفاعی را فهرست کن"),
            ("Git؟", "دستورات git داخل این برنامه چیست؟"),
            ("Agent ON", "agent on"),
            ("سشن جدید", "/new"),
        ]:
            ctk.CTkButton(
                self._term_btn_row2, text=lab, width=100, height=28,
                fg_color="#102010", text_color="#66ff66", border_width=1, border_color="#2a5a2a",
                command=lambda c=cmd: self._term_run_line(c),
            ).pack(side="left", padx=2, pady=2)
        self.term_out = ctk.CTkTextbox(
            fr, fg_color="#0c0c0c", text_color="#33ff33",
            font=ctk.CTkFont(family="Consolas", size=13),
        )
        self.term_out.grid(row=2, column=0, sticky="nsew", padx=4, pady=4)
        self.term_out.insert("1.0", self._term_banner())
        self.term_out.configure(state="disabled")
        row = ctk.CTkFrame(fr, fg_color="#0c0c0c")
        row.grid(row=3, column=0, sticky="ew", padx=4, pady=4)
        row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(row, text="user@gguf:~$", text_color="#33ff33",
                     font=ctk.CTkFont(family="Consolas", size=13, weight="bold")).grid(row=0, column=0, padx=(4, 6))
        self.term_in = ctk.CTkEntry(
            row, fg_color="#1a1a1a", text_color="#33ff33", border_color="#33ff33",
            font=ctk.CTkFont(family="Consolas", size=13),
        )
        self.term_in.grid(row=0, column=1, sticky="ew")
        self.term_in.bind("<Return>", lambda e: self._term_submit())
        ctk.CTkButton(row, text="Enter", width=70, fg_color="#1a1a1a", text_color="#33ff33",
                      border_width=1, border_color="#33ff33", command=self._term_submit).grid(row=0, column=2, padx=4)
        self.term_cwd = workspace_dir()
        self._restored_session = False
        self.term_history: list[str] = []
        self.term_hist_idx = -1
        self.term_in.bind("<Up>", self._term_hist_up)
        self.term_in.bind("<Down>", self._term_hist_down)

    def _build_api_page(self):
        fr = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["api"] = fr
        ctk.CTkLabel(fr, text="API محلی (OpenAI-compatible)", font=ui_font(18, "bold")).pack(anchor="e", pady=8)
        ctk.CTkLabel(fr, text="scripts/start_openai_api.bat — پورت 8787", text_color="gray").pack(anchor="e")
        box = ctk.CTkTextbox(fr, height=360)
        box.pack(fill="both", expand=True, pady=8)
        sample = (
            "کلید ابری لازم نیست.\n\n"
            "1) scripts\\start_openai_api.bat\n"
            "2) GET  http://127.0.0.1:8787/v1/models\n"
            "3) POST http://127.0.0.1:8787/v1/chat/completions\n\n"
            "PowerShell:\n"
            "Invoke-RestMethod http://127.0.0.1:8787/v1/models\n"
        )
        box.insert("1.0", sample)
        box.configure(state="disabled")
        ctk.CTkButton(fr, text="باز کردن پوشه scripts", command=lambda: self._open_path(ROOT / "scripts")).pack(anchor="e", pady=4)

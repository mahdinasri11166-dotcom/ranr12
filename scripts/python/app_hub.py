# -*- coding: utf-8 -*-
"""
Elf Ranr — Unified desktop hub
Sidebar drawer: Chat | Models | Agent | OSINT/Case | Settings | Doctor
Team: توسعه نو
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import customtkinter as ctk
    from tkinter import filedialog, messagebox
    _HAS_CTK = True
except ImportError:
    ctk = None  # type: ignore
    _HAS_CTK = False

from config_loader import (
    ROOT,
    list_models,
    load_ini,
    save_ini,
    load_profile,
    workspace_dir,
    sessions_dir,
    identity_system_suffix,
    load_approval_policy,
)
from agent_tools import execute_tool, needs_approval, tools_schema_for_prompt
# UI mixins loaded via hub_bootstrap.load_mixins (soft-fail each module)
try:
    from security_tools import ApprovalDialog  # dialog helper only
except ImportError:
    ApprovalDialog = None  # type: ignore
try:
    from tool_gate import run_tool_gated, list_callable_tools, format_gate_message
except ImportError:
    def run_tool_gated(name, arguments=None, **kw):
        return execute_tool(name, arguments)
    def list_callable_tools():
        return {"ok": False}

try:
    from intent_router import route_intent, persian_tool_examples
except Exception:
    def route_intent(text): return None
    def persian_tool_examples(): return ""

from app_logging import get_logger
from hub_bootstrap import read_version, bind_all_ui, safe_int as _hub_safe_int
log = get_logger("hub")

APP_VERSION = read_version()



def _safe_int(val, default=0, lo=None, hi=None):
    try:
        n = int(float(str(val).strip()))
    except Exception:
        return default
    if lo is not None:
        n = max(lo, n)
    if hi is not None:
        n = min(hi, n)
    return n


def _safe_float(val, default=0.0, lo=None, hi=None):
    try:
        n = float(str(val).strip())
    except Exception:
        return default
    if lo is not None:
        n = max(lo, n)
    if hi is not None:
        n = min(hi, n)
    return n


# engine / router imported lazily in AppHub.__init__ for faster cold start

# Unified visual tokens — one coherent dark shell
UI = {
    # Premium dark shell — Grok-inspired
    "bg": "#030712",
    "panel": "#0b1220",
    "panel2": "#111827",
    "card": "#151c2c",
    "card_hover": "#1e293b",
    "border": "#334155",
    "border_soft": "#1e293b",
    "accent": "#a3e635",
    "accent2": "#38bdf8",
    "accent3": "#c084fc",
    "ok": "#4ade80",
    "warn": "#fbbf24",
    "danger": "#fb7185",
    "muted": "#94a3b8",
    "text": "#f8fafc",
    "text_dim": "#cbd5e1",
    "nav_hover": "#1e293b",
    "nav_active": "#1e3a5f",
    "user_bubble": "#1e3a5f",
    "asst_bubble": "#0f172a",
    "system": "#64748b",
    "glow": "#a3e635",
    "input_bg": "#0f172a",
}

# Fonts with good Persian coverage on Windows 7+
_FA_FONT_CANDIDATES = ("Tahoma", "Segoe UI", "Arial", "B Nazanin", "Tahoma")


def ui_font(size: int = 13, weight: str = "normal"):
    if not _HAS_CTK:
        return None
    for family in _FA_FONT_CANDIDATES:
        try:
            return ctk.CTkFont(family=family, size=size, weight=weight)
        except Exception:
            continue
    try:
        return ctk.CTkFont(size=size, weight=weight)
    except Exception:
        return None


bind_all_ui(UI, ui_font)

def load_router_config(*a, **k):
    from model_router import load_router_config as _f
    return _f(*a, **k)

def save_router_config(*a, **k):
    from model_router import save_router_config as _f
    return _f(*a, **k)

def resolve_model_path(*a, **k):
    from model_router import resolve_model_path as _f
    return _f(*a, **k)

def extract_tool_json(*a, **k):
    from model_router import extract_tool_json as _f
    return _f(*a, **k)



def _app_bases():
    from hub_bootstrap import load_mixins
    bases = list(load_mixins())
    if not bases:
        # minimal shell if all mixins fail to import
        bases = []
    bases.append(ctk.CTk if _HAS_CTK else object)
    return tuple(bases)


class AppHub(*_app_bases()):
    # منوی اصلی کوتاه — بقیه در «مرکز ابزار»
    NAV = [
        ("chat", "💬  چت"),
        ("models", "📦  مدل‌ها"),
        ("sessions", "🗂  گفتگوها"),
        ("tools", "🛠  مرکز ابزار"),
        ("toolbox", "🧰  نصب ابزار"),
        ("settings", "⚙  تنظیمات"),
        ("about", "ℹ  درباره"),
    ]

    def __init__(self):
        super().__init__()
        self.title(f"Elf Ranr  ·  v{APP_VERSION}")
        self.geometry("1360x880")
        self.minsize(1024, 680)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        try:
            self.configure(fg_color=UI["bg"])
        except Exception:
            pass
        self._rtl = True
        # قلم پیش‌فرض رابط برای فارسی خوانا روی ویندوز ۷
        try:
            self._ui_font = ui_font(13)
            self._ui_font_bold = ui_font(13, "bold")
            self._ui_font_title = ui_font(18, "bold")
        except Exception:
            self._ui_font = self._ui_font_bold = self._ui_font_title = None

        self.cfg = load_ini()
        from engine import LocalEngine
        from model_router import DualModelRouter
        self.engine = LocalEngine()
        self.router = DualModelRouter()
        self.messages: list[dict] = []
        self.attachments: list[Path] = []
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_title = f"Chat {self.session_id}"
        self.agent_mode = True
        self.osint_mode = False
        self.busy = False
        self._asst_started = False
        self._token_buf = []
        self._token_flush_id = None
        self.system_prompt = self.cfg.get("system_prompt") or ("You are a helpful assistant. When context from books (RAG) or the web is provided, read it carefully and base your final answer on those sources plus tools results.")
        self.current_page = "chat"
        self.drawer_open = True
        self._model_loading = False
        self._last_send_ts = 0.0
        self.term_cwd = workspace_dir()
        self._restored_session = False
        self._restored_session = False
        self._token_buf = []
        self._token_flush_id = None
        self._filter_after = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        # Drawer
        self.drawer = ctk.CTkFrame(self, width=248, corner_radius=0, fg_color=UI["panel"], border_width=0)
        self.drawer.grid(row=0, column=0, sticky="nsw")
        self.drawer.grid_propagate(False)

        self.brand_bar = ctk.CTkFrame(self.drawer, height=4, fg_color=UI["accent"], corner_radius=0)
        self.brand_bar.pack(fill="x", side="top")
        brand = ctk.CTkFrame(self.drawer, fg_color="transparent")
        brand.pack(fill="x", padx=10, pady=(14, 8))
        ctk.CTkLabel(brand, text="◆ GGUF", font=ui_font(22, "bold"), text_color=UI["accent"]).pack(anchor="e")
        ctk.CTkLabel(brand, text=f"Runner  ·  v{APP_VERSION}", text_color=UI["muted"], font=ui_font(12)).pack(anchor="e")
        ctk.CTkLabel(brand, text="توسعه نو", text_color=UI["text_dim"], font=ui_font(11)).pack(anchor="e", pady=(2, 0))

        self.nav_scroll = ctk.CTkScrollableFrame(self.drawer, fg_color="transparent", height=520)
        self.nav_scroll.pack(fill="both", expand=True, padx=6, pady=4)
        self.nav_btns = {}
        for key, label in self.NAV:
            b = ctk.CTkButton(
                self.nav_scroll,
                text=label,
                anchor="e",
                height=40,
                corner_radius=12,
                fg_color="transparent",
                text_color=UI["text"],
                hover_color=UI["nav_hover"],
                border_width=0,
                font=ui_font(13),
                command=lambda k=key: self.show_page(k),
            )
            b.pack(fill="x", padx=8, pady=3)
            self.nav_btns[key] = b

        ctk.CTkButton(
            self.drawer,
            text="☰  بستن/باز کردن کشو",
            height=32,
            fg_color="#333",
            command=self.toggle_drawer,
        ).pack(side="bottom", fill="x", padx=10, pady=12)

        # Main area
        self.main = ctk.CTkFrame(self, corner_radius=0, fg_color=UI["bg"])
        self.main.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=1)

        # Global top bar (always visible above pages)
        self.topbar = ctk.CTkFrame(self.main, height=56, fg_color=UI["card"], corner_radius=18, border_width=1, border_color=UI["border"])
        self.topbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.topbar.grid_propagate(False)
        self.top_dot = ctk.CTkLabel(self.topbar, text="●", text_color=UI["accent"], font=ctk.CTkFont(size=12))
        self.top_dot.pack(side="left", padx=(14, 4), pady=10)
        self.top_model = ctk.CTkLabel(self.topbar, text="مدل فعال: —", font=ui_font(13, "bold"))
        self.top_model.pack(side="left", padx=4, pady=10)
        self.top_badges = ctk.CTkLabel(self.topbar, text="", text_color=UI["muted"])
        self.top_badges.pack(side="left", padx=8)
        self.top_session = ctk.CTkLabel(self.topbar, text="", text_color=UI["muted"])
        self.top_session.pack(side="left", padx=8)
        ctk.CTkButton(self.topbar, text="☰ منو", width=72, height=28, fg_color=UI["accent"],
                      text_color="#0a0a0a", command=self.toggle_drawer).pack(side="right", padx=6)
        ctk.CTkButton(self.topbar, text="ابزارها", width=72, height=28, fg_color=UI["panel"],
                      command=lambda: self.show_page("tools")).pack(side="right", padx=4)
        ctk.CTkButton(self.topbar, text="مدل‌ها", width=70, height=28, fg_color=UI["panel"],
                      command=lambda: self.show_page("models")).pack(side="right", padx=4)


        self.pages: dict[str, ctk.CTkFrame] = {}
        self._pages_built: set[str] = set()
        # Fast first paint: chat only; other pages on demand (critical on Win7)
        self._build_chat_page()
        self._pages_built.add("chat")
        try:
            from engine import is_legacy_windows
            _legacy_boot = bool(is_legacy_windows())
        except Exception:
            _legacy_boot = False
        if not _legacy_boot:
            for _name, _fn in (
                ("models", self._build_models_page),
                ("sessions", self._build_sessions_page),
                ("term", self._build_term_page),
                ("agent", self._build_agent_page),
                ("osint", self._build_osint_page),
                ("git", self._build_git_page),
                ("rag", self._build_rag_page),
                ("plugins", self._build_plugins_page),
                ("settings", self._build_settings_page),
                ("doctor", self._build_doctor_page),
                ("api", self._build_api_page),
                ("about", self._build_about_page),
                ("tools", self._build_tools_hub_page),
                ("toolbox", self._build_toolbox_page),
                ("home", self._build_home_page),
            ):
                try:
                    _fn()
                    self._pages_built.add(_name)
                except Exception:
                    log.exception("build page %s", _name)
        else:
            # stubs so show_page does not KeyError before lazy build
            try:
                self._build_models_page()
                self._pages_built.add("models")
                self._build_tools_hub_page()
                self._pages_built.add("tools")
                self._build_settings_page()
                self._pages_built.add("settings")
                self._build_about_page()
                self._pages_built.add("about")
            except Exception:
                log.exception("legacy minimal pages")

        # status bar
        self.status = ctk.CTkLabel(self, text="  ●  آماده به کار", anchor="w", height=34, text_color=UI["text_dim"], fg_color=UI["panel"], font=ui_font(12))
        self.status.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 4))

        self.show_page("chat")

        try:
            from pentest_tools import set_approval_callback
            def _pentest_approve(tool_name, target):
                try:
                    return bool(messagebox.askyesno(
                        "تأیید تست نفوذ",
                        f"ابزار: {tool_name}\nهدف: {target}\n\n"
                        "فقط روی دارایی مجاز خودتان.\nادامه؟",
                    ))
                except Exception:
                    return False
            set_approval_callback(_pentest_approve)
        except Exception:
            pass

        # deferred startup — avoid piling UI work on first paint
        self.after(150, self._refresh_models_ui)
        try:
            from engine import is_legacy_windows as _ilw
            if not _ilw():
                self.after(350, self._try_autoload_model)
        except Exception:
            self.after(350, self._try_autoload_model)
        self.after(700, self._restore_last_session_soft)
        self.after(200, self._safe_boot_status)
        self.after(900, self._status_tools_hint)
        self.after(450, self._sync_router_switch)
        self.after(1100, self._maybe_first_run)
        self.bind_all("<Control-Return>", lambda e: self._on_send())
        self.bind_all("<Control-n>", lambda e: self._handle_slash("/new"))
        self.bind_all("<Control-s>", lambda e: self._handle_slash("/save"))
        self.bind_all("<Control-m>", lambda e: self.show_page("models"))
        self.bind_all("<Control-b>", lambda e: self.toggle_drawer())
        self._log_chat(
            "system",
            f"Elf Ranr v{APP_VERSION}\n"
            "۱) از «مدل‌ها» فایل را لود کنید\n"
            "۲) اینجا چت کنید — ایجنت را روشن بگذارید تا ابزارها خودکار کار کنند\n"
            "۳) قابلیت‌های بیشتر: «مرکز ابزار»",
        )

    # ---------- drawer ----------



    def _bind_clipboard(self, widget):
        """Enable Ctrl+C/V/X/A and right-click paste on text widgets."""
        if widget is None:
            return
        def _copy(e=None):
            try:
                try:
                    sel = widget.get("sel.first", "sel.last")
                except Exception:
                    return "break"
                self.clipboard_clear()
                self.clipboard_append(sel)
            except Exception:
                pass
            return "break"
        def _paste(e=None):
            try:
                txt = self.clipboard_get()
            except Exception:
                return "break"
            try:
                widget.insert("insert", txt)
            except Exception:
                try:
                    # disabled textbox: temporarily enable
                    st = str(widget.cget("state"))
                    widget.configure(state="normal")
                    widget.insert("insert", txt)
                    if st == "disabled":
                        widget.configure(state="disabled")
                except Exception:
                    pass
            return "break"
        def _cut(e=None):
            _copy()
            try:
                widget.delete("sel.first", "sel.last")
            except Exception:
                pass
            return "break"
        def _select_all(e=None):
            try:
                widget.tag_add("sel", "1.0", "end-1c")
            except Exception:
                try:
                    widget.select_range(0, "end")
                except Exception:
                    pass
            return "break"
        for seq, fn in (
            ("<Control-c>", _copy), ("<Control-C>", _copy),
            ("<Control-v>", _paste), ("<Control-V>", _paste),
            ("<Control-x>", _cut), ("<Control-X>", _cut),
            ("<Control-a>", _select_all), ("<Control-A>", _select_all),
        ):
            try:
                widget.bind(seq, fn)
            except Exception:
                pass

    def toggle_drawer(self):
        try:
            if self.drawer_open:
                self.drawer.grid_remove()
                self.drawer_open = False
                self.set_status("منو بسته شد — برای باز کردن «☰ منو» را بزنید")
            else:
                self.drawer.grid(row=0, column=0, sticky="nsw")
                self.drawer_open = True
                try:
                    self.drawer.lift()
                except Exception:
                    pass
                self.set_status("منو باز است")
        except Exception as e:
            # fail-safe: force open
            try:
                self.drawer.grid(row=0, column=0, sticky="nsw")
                self.drawer_open = True
            except Exception:
                pass
            self.set_status(f"منو: {e}")


    def _refresh_topbar(self):
        try:
            name = self.engine.model_path.name if self.engine.model_path else "—"
            self.top_model.configure(text=f"مدل: {name}")
            badges = []
            if self.agent_mode:
                badges.append("Agent ON")
            if self.osint_mode:
                badges.append("OSINT ON")
            if self.busy:
                badges.append("Busy…")
            self.top_badges.configure(text="  ·  ".join(badges) if badges else "آماده")
            try:
                st = getattr(self, "session_title", "") or ""
                self.top_session.configure(text=(f"·  {st[:36]}" if st else ""))
            except Exception:
                pass
        except Exception:
            pass


    def _ensure_page(self, key: str) -> None:
        """Build page on first open (Win7 performance)."""
        if key in getattr(self, "_pages_built", set()) and key in self.pages:
            return
        builders = {
            "chat": "_build_chat_page",
            "models": "_build_models_page",
            "sessions": "_build_sessions_page",
            "term": "_build_term_page",
            "agent": "_build_agent_page",
            "osint": "_build_osint_page",
            "git": "_build_git_page",
            "rag": "_build_rag_page",
            "plugins": "_build_plugins_page",
            "settings": "_build_settings_page",
            "doctor": "_build_doctor_page",
            "api": "_build_api_page",
            "about": "_build_about_page",
            "tools": "_build_tools_hub_page",
            "toolbox": "_build_toolbox_page",
            "home": "_build_home_page",
        }
        fn = builders.get(key)
        if not fn:
            return
        meth = getattr(self, fn, None)
        if not callable(meth):
            return
        try:
            meth()
            self._pages_built = getattr(self, "_pages_built", set())
            self._pages_built.add(key)
        except Exception:
            log.exception("ensure_page %s", key)

    def show_page(self, key: str, force: bool = False):
        actions = {
            "secstatus": "_show_security_status",
            "secinstall": "_auto_install_scanners",
            "searchcache": "_show_search_cache",
            "browsecache": "_show_browser_cache",
            "autolearn": "_show_auto_learn",
            "finetune": "_show_finetune",
            "redteam": "_show_redteam_status",
            "zeroday": "_show_zero_day_status",
        }
        if key in actions:
            fn = getattr(self, actions[key], None)
            if callable(fn):
                try:
                    fn()
                except Exception as e:
                    try:
                        messagebox.showerror("ابزار", str(e))
                    except Exception:
                        pass
            key = "tools" if "tools" in self.pages else key
        try:
            self._ensure_page(key)
        except Exception:
            pass
        if key not in self.pages:
            key = "chat" if "chat" in getattr(self, "pages", {}) else ("home" if "home" in getattr(self, "pages", {}) else key)

        same = (getattr(self, "current_page", None) == key) and not force
        prev = getattr(self, "current_page", None)
        self.current_page = key

        # Page switch: only hide previous + show current (not all pages)
        if not same:
            try:
                if prev and prev in self.pages and prev != key:
                    self.pages[prev].grid_remove()
            except Exception:
                pass
            try:
                self.pages[key].grid(row=1, column=0, sticky="nsew")
            except Exception:
                for k, fr in self.pages.items():
                    try:
                        if k == key:
                            fr.grid(row=1, column=0, sticky="nsew")
                        else:
                            fr.grid_remove()
                    except Exception:
                        pass
            # Nav highlight: only prev + current
            try:
                if prev and prev in self.nav_btns:
                    self.nav_btns[prev].configure(fg_color="transparent", text_color=UI["text"], hover_color=UI["nav_hover"])
                if key in self.nav_btns:
                    self.nav_btns[key].configure(fg_color=UI["nav_active"], text_color=UI["accent"], hover_color=UI["nav_hover"])
            except Exception:
                for k, b in self.nav_btns.items():
                    try:
                        if k == key:
                            b.configure(fg_color=UI["nav_active"], text_color=UI["accent"], hover_color=UI["nav_hover"])
                        else:
                            b.configure(fg_color="transparent", text_color=UI["text"], hover_color=UI["nav_hover"])
                    except Exception:
                        pass
            try:
                self.status.configure(text=f"  ●  {key}  ·  v{APP_VERSION}")
            except Exception:
                pass
            try:
                self._refresh_topbar()
            except Exception:
                pass

        if same and key not in ("sessions", "models", "doctor", "git", "plugins"):
            return
        if key == "models":
            self._refresh_models_ui()
        elif key == "sessions":
            self._refresh_sessions_ui()
        elif key == "home":
            self._refresh_home()
        elif key == "git":
            self._refresh_git()
        elif key == "plugins":
            self._refresh_plugins()
        elif key == "doctor":
            self._run_doctor_ui()


    def _filter_tools_cards(self):
        q = ""
        try:
            q = (self._tools_filter.get() or "").strip().lower()
        except Exception:
            return
        cards = getattr(self, "_tools_cards", []) or []
        visible = []
        for card, title, desc, key in cards:
            blob = f"{title} {desc} {key}".lower()
            show = (not q) or (q in blob)
            try:
                if show:
                    visible.append((card, title, desc, key))
                    card.grid()
                else:
                    card.grid_remove()
            except Exception:
                pass
        # reflow visible in 3 columns
        for i, (card, title, desc, key) in enumerate(visible):
            r, c = divmod(i, 3)
            try:
                card.grid(row=r, column=c, sticky="nsew", padx=8, pady=8)
            except Exception:
                pass






    def _refresh_home(self):
        models = list_models()
        lines = [
            f"نسخه: {APP_VERSION}",
            f"تعداد مدل‌ها: {len(models)}",
            f"مدل فعال: {self.engine.model_path.name if self.engine.model_path else '—'}",
            f"ایجنت: {'روشن' if self.agent_mode else 'خاموش'}  |  وب: {'روشن' if self.osint_mode else 'خاموش'}",
            f"صفحه فعلی: {getattr(self, 'current_page', '—')}",
            f"Workspace: {workspace_dir()}",
            f"سشن: {getattr(self, 'session_id', '—')}",
        ]
        self._refresh_topbar()
        if not models:
            lines.append("")
            lines.append("هنوز مدلی ندارید → دکمه «افزودن مدل» را بزنید.")
        marker = ROOT / "workspace" / ".first_run_done.json"
        if not marker.exists():
            lines.append("")
            lines.append("پیشنهاد: از تنظیمات → ویزارد اولین اجرا را یک‌بار طی کنید.")
        self.home_info.configure(state="normal")
        self.home_info.delete("1.0", "end")
        self.home_info.insert("1.0", "\n".join(lines))
        self.home_info.configure(state="disabled")


    # _build_sessions_page -> ui.pages.HubPagesMixin






















    def _status_tools_hint(self):
        try:
            from agent_tools import TOOLS
            n = len(TOOLS)
            mode = "بدون مدل"
            try:
                if getattr(self.engine, "llm", None):
                    mode = "با مدل"
            except Exception:
                pass
            self.set_status(f"آماده | {mode} | {n} ابزار | Agent={'روشن' if getattr(self, 'agent_mode', True) else 'خاموش'}")
        except Exception:
            pass

def main():
    print("[UI] main() enter", flush=True)
    if not _HAS_CTK:
        print("[ERROR] customtkinter / tkinter is not available.")
        print("Run SETUP.bat or reinstall the full offline Setup EXE.")
        try:
            input("Press Enter to close...")
        except Exception:
            pass
        raise SystemExit(1)
    try:
        for d in ("models", "sessions", "workspace", "memory", "books", "logs"):
            (ROOT / d).mkdir(parents=True, exist_ok=True)
        try:
            from hub_bootstrap import load_mixins as _lm
            print("[UI] mixins", len(_lm()), flush=True)
        except Exception as _e:
            print("[UI] mixins err", _e, flush=True)
        print("[UI] creating AppHub...", flush=True)
        app = AppHub()
        print("[UI] AppHub ready — mainloop", flush=True)
        try:
            models = list_models()
            if not models:
                app.set_status("آماده | بدون مدل — چت با RAG/وب/ابزار فعال است؛ با لود مدل، چت با مدل هم فعال می‌شود")
                app.after(600, lambda: app._log_chat(
                    "system",
                    "مدل GGUF لود نشده. رابط باز است.\n"
                    "• چت بدون مدل: همین الان فعال (کتاب‌ها + وب + ابزار)\n• چت با مدل: فایل .gguf را در مدل‌ها لود کنید\n• تنظیمات → حالت چت: خودکار / با مدل / بدون مدل\n"
                    "• برای چت کامل: یک فایل .gguf در پوشه models بگذارید و از صفحه «مدل‌ها» لود کنید."
                ))
        except Exception:
            pass
        app.protocol("WM_DELETE_WINDOW", app.destroy)
        app.mainloop()
    except Exception:
        traceback.print_exc()
        try:
            log_path = ROOT / "logs" / "launch.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as f:
                f.write("\n--- app_hub crash ---\n")
                traceback.print_exc(file=f)
        except Exception:
            pass
        print("\n[ERROR] UI crashed. See logs\\launch.log")
        try:
            input("Press Enter to close...")
        except Exception:
            pass
        raise SystemExit(1)


if __name__ == "__main__":
    main()

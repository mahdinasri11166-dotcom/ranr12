# -*- coding: utf-8 -*-
"""Model router UI and boot helpers"""
from __future__ import annotations

class RouterUIMixin:

    def _toggle_router(self):
        cfg = load_router_config()
        cfg["enabled"] = bool(self.router_sw.get())
        cfg["tool_model"] = (self.router_tool_var.get() or "").strip()
        save_router_config(cfg)
        self.router.cfg = cfg
        if not cfg["enabled"]:
            self.router.unload()
        self.set_status("Router: " + ("ON" if cfg["enabled"] else "OFF"))

    def _save_router_ui(self):
        cfg = load_router_config()
        cfg["tool_model"] = (self.router_tool_var.get() or "").strip()
        cfg["enabled"] = bool(self.router_sw.get()) if hasattr(self, "router_sw") else cfg.get("enabled")
        save_router_config(cfg)
        self.router.cfg = cfg
        messagebox.showinfo("Router", "ذخیره شد. مدل ابزار باید در models\\ باشد.")

    def _sync_router_switch(self):
        try:
            cfg = load_router_config()
            if hasattr(self, "router_sw"):
                if cfg.get("enabled"):
                    self.router_sw.select()
                else:
                    self.router_sw.deselect()
            if hasattr(self, "router_tool_var"):
                self.router_tool_var.set(str(cfg.get("tool_model") or ""))
        except Exception:
            pass



    # _build_term_page -> ui.pages.HubPagesMixin

    def _safe_boot_status(self):
        try:
            self.set_status(f"آماده · Elf Ranr v{APP_VERSION}")
        except Exception:
            pass

    def _maybe_first_run(self):
        marker = ROOT / "workspace" / ".first_run_done.json"
        if marker.exists():
            return
        # non-blocking tip only — full wizard from settings
        try:
            if messagebox.askyesno(
                "اولین اجرا",
                "به نظر می‌رسد اولین اجراست.\nویزارد را باز کنیم؟\n(بعداً از تنظیمات هم می‌توانید)",
            ):
                self._launch_wizard()
        except Exception:
            pass

# -*- coding: utf-8 -*-
"""Tool hub dialogs and maintenance actions"""
from __future__ import annotations

class ToolsDialogsMixin:

    def _show_search_cache(self):
        try:
            stats = execute_tool("search_cache_stats", {})
            listing = execute_tool("search_cache_list", {"limit": 15})
            msg = json.dumps({"stats": stats, "recent": listing}, ensure_ascii=False, indent=2)[:3200]
            if messagebox.askyesno("کش جستجو", msg + "\n\nپاک کردن کل کش؟"):
                res = execute_tool("search_cache_clear", {"only_expired": False})
                messagebox.showinfo("کش", json.dumps(res, ensure_ascii=False))
        except Exception as e:
            messagebox.showerror("کش جستجو", str(e))

    def _show_browser_cache(self):
        try:
            stats = execute_tool("browser_cache_scan", {})
            msg = json.dumps(stats, ensure_ascii=False, indent=2)[:3000]
            if messagebox.askyesno("کش مرورگر", msg + "\n\nپاک کردن کش همه مرورگرها؟\n(مرورگر را ببندید)"):
                res = execute_tool("browser_cache_clear", {"browser": "all", "confirm": True})
                messagebox.showinfo("کش مرورگر", json.dumps(res, ensure_ascii=False, indent=2)[:2500])
        except Exception as e:
            messagebox.showerror("کش مرورگر", str(e))

    def _show_auto_learn(self):
        try:
            stats = execute_tool("auto_learn_dataset_stats", {})
            queue = execute_tool("auto_learn_list_queue", {})
            hint = execute_tool("auto_learn_finetune_hint", {})
            msg = json.dumps({"stats": stats, "queue": queue, "hint": hint}, ensure_ascii=False, indent=2)[:3200]
            if messagebox.askyesno("یادگیری خودکار", msg + "\n\nاجرای صف یادگیری (تا ۳ موضوع)؟"):
                res = execute_tool("auto_learn_run_queue", {"max_jobs": 3})
                messagebox.showinfo("یادگیری", json.dumps(res, ensure_ascii=False, indent=2)[:2500])
        except Exception as e:
            messagebox.showerror("یادگیری", str(e))

    def _show_finetune(self):
        try:
            st = execute_tool("finetune_status", {})
            if messagebox.askyesno("مسیر وزن", json.dumps(st, ensure_ascii=False, indent=2)[:2500] + "\n\nساخت اسکریپت‌های آموزش؟"):
                res = execute_tool("finetune_prepare_scripts", {})
                messagebox.showinfo("Fine-tune", json.dumps(res, ensure_ascii=False, indent=2)[:3000])
        except Exception as e:
            messagebox.showerror("Fine-tune", str(e))



    # _build_tools_hub_page -> ui.pages.HubPagesMixin


    # _build_home_page -> ui.pages.HubPagesMixin

    def _show_audit(self):
        import time as _t
        res = execute_tool("audit_list", {"limit": 40})
        items = res.get("items") or []
        lines = []
        for it in items[:40]:
            ts = it.get("ts")
            try:
                tstr = _t.strftime("%H:%M:%S", _t.localtime(float(ts)))
            except Exception:
                tstr = "?"
            lines.append(f"{tstr}  {it.get('tool')}  ok={it.get('ok')}  err={it.get('error') or '-'}")
        messagebox.showinfo("Audit", ("\n".join(lines) if lines else "خالی")[:2500])

    def _check_update(self):
        res = execute_tool("update_check", {})
        messagebox.showinfo("به‌روزرسانی", json.dumps(res, ensure_ascii=False, indent=2)[:1500])

    def _download_update(self):
        if not messagebox.askyesno("به‌روزرسانی", "دانلود آخرین Setup/zip از GitHub Releases؟"):
            return
        try:
            from update_check import download_latest_asset
            res = download_latest_asset()
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        messagebox.showinfo("دانلود", json.dumps(res, ensure_ascii=False, indent=2)[:1500])


    # _build_api_page -> ui.pages.HubPagesMixin

    def _restore_backup(self):
        res = execute_tool("backup_restore", {})
        messagebox.showinfo("بازیابی", json.dumps(res, ensure_ascii=False, indent=2)[:1500])
        try:
            self._refresh_sessions_ui()
        except Exception:
            pass

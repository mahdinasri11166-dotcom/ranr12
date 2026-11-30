# -*- coding: utf-8 -*-
"""Session list / load / save"""
from __future__ import annotations

class SessionsFlowMixin:

    def _schedule_session_filter(self):
        try:
            if self._session_filter_after:
                self.after_cancel(self._session_filter_after)
        except Exception:
            pass
        self._session_filter_after = self.after(200, lambda: self._refresh_sessions_ui(force=False))

    def _clear_session_filter(self):
        try:
            self.session_search.delete(0, "end")
        except Exception:
            pass
        self._refresh_sessions_ui(force=True)

    def _enforce_session_limit_ui(self):
        try:
            from session_store import enforce_session_limit, session_prefs
            r = enforce_session_limit()
            messagebox.showinfo("سشن‌ها", f"نگه‌داری تا {session_prefs().get('max_sessions')} مورد.\nحذف‌شده: {len(r.get('removed') or [])}")
            self._refresh_sessions_ui(force=True)
        except Exception as e:
            messagebox.showerror("سشن‌ها", str(e))

    def _apply_current_topic(self):
        topic = ""
        try:
            topic = (self.session_topic_edit.get() or "").strip()
        except Exception:
            pass
        if not topic:
            messagebox.showinfo("موضوع", "موضوع را بنویسید")
            return
        self.session_topic_name = topic
        try:
            path = sessions_dir() / f"session_{self.session_id}.json"
            if path.exists():
                from session_store import session_set_topic
                session_set_topic(path.name, topic)
            messagebox.showinfo("موضوع", f"موضوع سشن: {topic}")
            self._refresh_sessions_ui(force=True)
        except Exception as e:
            messagebox.showerror("موضوع", str(e))

    def _refresh_sessions_ui(self, force: bool = True):
        try:
            from session_store import session_list, list_topics
            q = ""
            try:
                q = (self.session_search.get() or "").strip()
            except Exception:
                pass
            topic = "all"
            try:
                topic = self.session_topic.get()
            except Exception:
                pass
            try:
                tops = ["all"] + list_topics()
                self.session_topic.configure(values=tops)
            except Exception:
                pass
            res = session_list(query=q or None, topic=None if topic == "all" else topic)
            items = res.get("sessions") or []
            for w in self.sessions_list.winfo_children():
                w.destroy()
            if not items:
                ctk.CTkLabel(self.sessions_list, text="سشنی یافت نشد", text_color=UI["muted"]).pack(pady=12)
                return
            for it in items:
                row = ctk.CTkFrame(self.sessions_list, fg_color=UI["card"], corner_radius=10)
                row.pack(fill="x", pady=4, padx=4)
                title = it.get("title") or it.get("file")
                meta = f"{it.get('topic', 'عمومی')} · {it.get('messages', 0)} پیام · {it.get('model') or '—'}"
                ctk.CTkLabel(row, text=title, font=ui_font(13, "bold"), anchor="e").pack(anchor="e", padx=8, pady=(6, 0))
                ctk.CTkLabel(row, text=meta, text_color=UI["muted"], font=ui_font(11), anchor="e").pack(anchor="e", padx=8)
                btns = ctk.CTkFrame(row, fg_color="transparent")
                btns.pack(anchor="w", padx=6, pady=6)
                path = Path(it.get("path") or (sessions_dir() / it["file"]))
                ctk.CTkButton(btns, text="باز", width=60, command=lambda p=path: self._load_session(p)).pack(side="left", padx=2)
                ctk.CTkButton(btns, text="موضوع", width=70, command=lambda p=path: self._rename_session_topic(p)).pack(side="left", padx=2)
                ctk.CTkButton(btns, text="نام", width=60, command=lambda p=path: self._rename_session(p)).pack(side="left", padx=2)
                ctk.CTkButton(btns, text="حذف", width=60, fg_color=UI["danger"], command=lambda p=path: self._delete_session(p)).pack(side="left", padx=2)
        except Exception as e:
            try:
                messagebox.showerror("سشن", str(e))
            except Exception:
                pass

    def _rename_session_topic(self, path: Path):
        try:
            from tkinter import simpledialog
            topic = simpledialog.askstring("موضوع", "موضوع این گفتگو:")
            if not topic:
                return
            from session_store import session_set_topic
            session_set_topic(path.name, topic)
            self._refresh_sessions_ui(force=True)
        except Exception as e:
            messagebox.showerror("موضوع", str(e))

    def _rename_session(self, path: Path):
        try:
            from tkinter import simpledialog
            data = json.loads(path.read_text(encoding="utf-8"))
            cur = (data.get("title") or path.stem)
            new = simpledialog.askstring("تغییر نام سشن", "عنوان جدید:", initialvalue=str(cur))
            if not new:
                return
            data["title"] = new.strip()
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self._session_cache = []
            self._refresh_sessions_ui(force=True)
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def _load_session(self, path: Path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.messages = list(data.get("messages") or [])
            self.session_id = str(data.get("session_id") or path.stem.replace("session_", "") or self.session_id)
            self.session_title = (data.get("title") or path.stem)
            # redraw transcript
            try:
                self.chat_box.configure(state="normal")
                self.chat_box.delete("1.0", "end")
                self.chat_box.configure(state="disabled")
            except Exception:
                pass
            for msg in self.messages:
                role = msg.get("role") or "assistant"
                content = msg.get("content") or ""
                if content:
                    self._log_chat(role, content)
            self.show_page("chat")
            self.set_status(f"سشن بارگذاری شد: {self.session_title}")
            self._refresh_topbar()
        except Exception as e:
            messagebox.showerror("سشن", str(e))

    def _delete_session(self, path: Path):
        if not messagebox.askyesno("حذف", f"حذف شود؟\n{path.name}"):
            return
        try:
            path.unlink()
            self._refresh_sessions_ui()
        except Exception as e:
            messagebox.showerror("خطا", str(e))

    # ---------- CHAT ----------

    def _autosave_session(self):
        """Silent save of current chat to sessions/."""
        try:
            from datetime import datetime, timezone
            from session_store import enforce_session_limit
            path = sessions_dir() / f"session_{self.session_id}.json"
            data = {
                "id": self.session_id,
                "title": getattr(self, "session_title", None) or f"Chat {self.session_id}",
                "topic": getattr(self, "session_topic_name", None) or "عمومی",
                "model": getattr(getattr(self, "engine", None), "model_path", None) and str(Path(self.engine.model_path).name),
                "profile": getattr(self, "profile_name", "default"),
                "messages": list(getattr(self, "messages", []) or []),
                "saved_at": datetime.now(timezone.utc).isoformat(),
            }
            path.write_text(__import__("json").dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            enforce_session_limit()
        except Exception:
            pass

    def _restore_last_session_soft(self):
        """Load last autosaved session messages if chat empty."""
        try:
            if self._restored_session or self.messages:
                return
            self._restored_session = True
            res = execute_tool("session_restore_last", {})
            if not res.get("ok"):
                return
            data = res.get("data") or {}
            msgs = data.get("messages") or []
            if not msgs:
                return
            self.messages = list(msgs)[-80:]
            self.session_id = data.get("id") or self.session_id
            for m in self.messages[-20:]:
                self._log_chat(m.get("role") or "user", str(m.get("content") or "")[:1500])
            self.set_status("آخرین سشن بازیابی شد")
        except Exception:
            pass

    def _backup_sessions(self):
        res = execute_tool("backup_sessions", {})
        messagebox.showinfo("پشتیبان", json.dumps(res, ensure_ascii=False, indent=2)[:1500])

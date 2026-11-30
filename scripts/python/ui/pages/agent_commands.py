# -*- coding: utf-8 -*-
"""Chat slash commands and agent shortcuts"""
from __future__ import annotations

class AgentCommandsMixin:

    def _try_chat_command(self, text: str) -> bool:
        """If message is a terminal-like command, run it in chat (no model needed)."""
        line = (text or "").strip()
        if not line:
            return False
        low = line.lower()
        parts = line.split()
        cmd = parts[0].lower() if parts else ""
        builtins = {
            "help", "?", "ls", "pwd", "cd", "models", "clear", "status", "doctor",
            "whoami", "cat", "agent", "new",
        }
        # single-token or known multi
        if cmd not in builtins and not low.startswith("cd ") and not low.startswith("cat "):
            if low not in ("agent on", "agent off", "/new"):
                return False
        self._log_chat("user", line)
        # ensure term_cwd
        if not hasattr(self, "term_cwd") or self.term_cwd is None:
            self.term_cwd = workspace_dir()
        self._restored_session = False

        def out(msg: str):
            self._log_chat("system", msg)

        if cmd in ("help", "?"):
            out(
                "دستورات چت/ترمینال:\n"
                "help · ls · pwd · cd <dir> · models · clear · status · doctor · whoami\n"
                "cat <file> · agent on/off · new\n"
                "دکمه‌های میانبر در صفحه ترمینال هم همین‌ها را می‌زنند.\n"
                "بقیه پیام‌ها → مدل AI"
            )
            return True
        if cmd == "clear" or low == "new" or low == "/new":
            self.messages.clear()
            self._clear_chat_view()
            out("سشن پاک شد")
            return True
        if cmd == "pwd":
            out(str(getattr(self, "term_cwd", workspace_dir())))
            return True
        if cmd == "whoami":
            out("user (GGUF Hub)")
            return True
        if cmd == "status":
            m = self.engine.model_path.name if self.engine.model_path else "none"
            out(f"model={m} | agent={self.agent_mode} | osint={self.osint_mode}")
            return True
        if cmd == "models":
            ms = list_models()
            out("\n".join(f"• {m.name}" for m in ms) if ms else "مدلی در models/ نیست")
            return True
        if cmd == "ls":
            try:
                target = self.term_cwd
                if len(parts) > 1:
                    target = (self.term_cwd / parts[1]).resolve()
                    if not str(target).startswith(str(workspace_dir().resolve())):
                        out("permission denied")
                        return True
                lines = []
                for x in sorted(target.iterdir()):
                    lines.append(x.name + ("/" if x.is_dir() else ""))
                out("\n".join(lines) if lines else "(empty)")
            except Exception as e:
                out(str(e))
            return True
        if cmd == "cd":
            if len(parts) < 2 or parts[1] == "~":
                self.term_cwd = workspace_dir()
            else:
                try:
                    nxt = (self.term_cwd / parts[1]).resolve()
                    if not str(nxt).startswith(str(workspace_dir().resolve())):
                        out("permission denied")
                        return True
                    if nxt.is_dir():
                        self.term_cwd = nxt
                    else:
                        out("not a directory")
                        return True
                except Exception as e:
                    out(str(e))
                    return True
            out(str(self.term_cwd))
            return True
        if cmd == "cat" and len(parts) > 1:
            try:
                fp = (self.term_cwd / parts[1]).resolve()
                if not str(fp).startswith(str(workspace_dir().resolve())):
                    out("permission denied")
                    return True
                out(fp.read_text(encoding="utf-8", errors="replace")[:8000])
            except Exception as e:
                out(str(e))
            return True
        if cmd == "doctor":
            res = execute_tool("doctor", {})
            lines = [str(res.get("summary_fa") or "")]
            for f in (res.get("findings") or [])[:15]:
                lines.append(f"[{f.get('level')}] {f.get('msg')}")
            out("\n".join(lines))
            return True
        if low in ("agent on", "agent"):
            self.agent_mode = True
            try:
                self.agent_sw.select()
            except Exception:
                pass
            out("Agent ON")
            return True
        if low == "agent off":
            self.agent_mode = False
            try:
                self.agent_sw.deselect()
            except Exception:
                pass
            out("Agent OFF")
            return True
        return False

    def _chat_cmd_btn(self, cmd: str):
        if not self._try_chat_command(cmd):
            # treat as message
            self._clear_input()
            self.input.insert(0, cmd)
            self._on_send()

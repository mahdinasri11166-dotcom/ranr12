# -*- coding: utf-8 -*-
"""Terminal command handling"""
from __future__ import annotations

class TerminalFlowMixin:

    def _term_banner(self) -> str:
        return (
            f"ترمینال Elf Ranr  ·  نسخه {APP_VERSION}\n"
            "مثل ترموکس: هر دستور سیستم اینجا اجرا می‌شود (cwd=workspace)\n"
            "داخلی: help · ls · pwd · cd · google <q> · ai <msg> · models\n"
            "جستجو بدون مدل: google کلمه\n\n"
        )

    def _term_write(self, text: str):
        self.term_out.configure(state="normal")
        self.term_out.insert("end", text)
        self.term_out.see("end")
        self.term_out.configure(state="disabled")

    def _term_submit(self):
        line = (self.term_in.get() or "").strip()
        self.term_in.delete(0, "end")
        if not line:
            return
        self._term_run_line(line)

    def _term_run_line(self, line: str):
        self._term_write(f"user@gguf:{self._term_prompt_path()}$ {line}\n")
        self.term_history.append(line)
        low = line.strip().lower()
        parts = line.split()
        cmd = parts[0].lower() if parts else ""

        if cmd in ("help", "?"):
            self._term_write(
                "دستورات داخلی:\n"
                "  help  ls  pwd  cd  cat  models  clear  doctor  status  whoami\n"
                "  google <query>   — جستجوی وب (بدون مدل)\n  suite            — وضعیت اسکنرهای امنیتی\n"
                "  ai <متن>        — ارسال به مدل (اگر لود باشد)\n"
                "هر دستور دیگر مثل ترموکس با شل سیستم اجرا می‌شود (cwd=workspace).\n"
            )
            return
        if cmd == "clear":
            self.term_out.configure(state="normal")
            self.term_out.delete("1.0", "end")
            self.term_out.insert("1.0", self._term_banner())
            self.term_out.configure(state="disabled")
            return
        if cmd == "pwd":
            self._term_write(str(self.term_cwd) + "\n")
            return
        if cmd == "whoami":
            self._term_write("user (GGUF Hub)\n")
            return
        if cmd == "status":
            m = self.engine.model_path.name if self.engine.model_path else "none"
            self._term_write(f"model={m} agent={self.agent_mode} osint={self.osint_mode} cwd={self.term_cwd}\n")
            return
        if cmd == "models":
            ms = list_models()
            if not ms:
                self._term_write("(no .gguf in models/) — از صفحه مدل‌ها دکمه افزودن را بزنید\n")
            else:
                for i, m in enumerate(ms):
                    self._term_write(f"  [{i}] {m.name}\n")
            return
        if cmd == "ls":
            try:
                target = self.term_cwd
                if len(parts) > 1:
                    target = (self.term_cwd / parts[1]).resolve()
                    if not str(target).startswith(str(workspace_dir().resolve())):
                        self._term_write("permission denied (outside workspace)\n")
                        return
                for x in sorted(target.iterdir()):
                    mark = "/" if x.is_dir() else ""
                    self._term_write(f"  {x.name}{mark}\n")
            except Exception as e:
                self._term_write(f"error: {e}\n")
            return
        if cmd == "cd":
            if len(parts) < 2 or parts[1] == "~":
                self.term_cwd = workspace_dir()
                self._term_write(str(self.term_cwd) + "\n")
                return
            try:
                nxt = (self.term_cwd / parts[1]).resolve()
                if not str(nxt).startswith(str(workspace_dir().resolve())):
                    self._term_write("permission denied (outside workspace)\n")
                    return
                if nxt.is_dir():
                    self.term_cwd = nxt
                    self._term_write(str(self.term_cwd) + "\n")
                else:
                    self._term_write("not a directory\n")
            except Exception as e:
                self._term_write(f"error: {e}\n")
            return
        if cmd == "cat" and len(parts) > 1:
            try:
                fp = (self.term_cwd / parts[1]).resolve()
                if not str(fp).startswith(str(workspace_dir().resolve())):
                    self._term_write("permission denied\n")
                    return
                data = fp.read_text(encoding="utf-8", errors="replace")[:8000]
                self._term_write(data + ("\n" if not data.endswith("\n") else ""))
            except Exception as e:
                self._term_write(f"error: {e}\n")
            return
        if low in ("agent on", "agent"):
            self.agent_mode = True
            try:
                self.agent_sw.select()
            except Exception:
                pass
            self._term_write("agent=ON\n")
            return
        if low in ("agent off",):
            self.agent_mode = False
            try:
                self.agent_sw.deselect()
            except Exception:
                pass
            self._term_write("agent=OFF\n")
            return
        if low in ("/new", "new"):
            self.messages.clear()
            self._term_write("session cleared\n")
            return
        if cmd == "doctor":
            res = execute_tool("doctor", {})
            self._term_write((res.get("summary_fa") or "") + "\n")
            for f in (res.get("findings") or [])[:12]:
                self._term_write(f"  [{f.get('level')}] {f.get('msg')}\n")
            return

        if cmd in ("bootstrap", "install-tools"):
            self._term_write("bootstrap requires confirmation — use GUI «نصب اسکنرها» or tools_auto_install confirm=true\n")
            def bwork():
                try:
                    res = execute_tool("tools_scan", {})
                except Exception as e:
                    res = {"error": str(e)}
                self.after(0, lambda: self._term_write(json.dumps(res, ensure_ascii=False, indent=2)[:6000] + "\n"))
            threading.Thread(target=bwork, daemon=True).start()
            return
        if cmd in ("redteam", "lab"):
            def rt_work():
                try:
                    res = execute_tool("redteam_lab_status", {})
                except Exception as e:
                    res = {"error": str(e)}
                self.after(0, lambda: self._term_write(json.dumps(res, ensure_ascii=False, indent=2)[:8000] + "\n"))
            threading.Thread(target=rt_work, daemon=True).start()
            return
        if cmd in ("suite", "secstatus", "scanners"):
            def suite_work():
                try:
                    res = execute_tool("security_suite_status", {})
                except Exception as e:
                    res = {"ok": False, "error": str(e)}
                def done():
                    self._term_write(json.dumps(res, ensure_ascii=False, indent=2)[:8000] + "\n")
                self.after(0, done)
            threading.Thread(target=suite_work, daemon=True).start()
            return
        if cmd == "echo":
            self._term_write((line.split(None, 1)[1] if " " in line else "") + "\n")
            return
        if cmd in ("export", "set") and "=" in line:
            # set VAR=value for this process env (session)
            try:
                body = line.split(None, 1)[1] if " " in line else line
                k, v = body.split("=", 1)
                import os as _os
                _os.environ[k.strip()] = v.strip().strip('"').strip("'")
                self._term_write(f"set {k.strip()}\n")
            except Exception as e:
                self._term_write(f"export error: {e}\n")
            return
        if cmd == "env":
            import os as _os
            keys = sorted(_os.environ.keys())
            for k in keys[:80]:
                self._term_write(f"{k}={_os.environ.get(k,'')[:120]}\n")
            if len(keys) > 80:
                self._term_write(f"... ({len(keys)} vars)\n")
            return

        # google search (no model needed)
        if cmd in ("google", "search", "g"):
            q = line.split(None, 1)[1].strip() if " " in line else ""
            if not q:
                self._term_write("usage: google <query>\n")
                return
            self._term_write(f"searching: {q}\n")
            def gwork():
                try:
                    res = execute_tool("osint_google", {"query": q, "max_results": 8})
                except Exception as e:
                    res = {"ok": False, "error": str(e)}
                def done():
                    if not res.get("ok"):
                        self._term_write(f"search error: {res.get('error')}\n")
                        return
                    for i, item in enumerate(res.get("results") or [], 1):
                        self._term_write(f"{i}. {item.get('title')}\n   {item.get('url')}\n   {item.get('snippet','')}\n")
                    self._term_write(f"({res.get('count', 0)} results)\n")
                self.after(0, done)
            threading.Thread(target=gwork, daemon=True).start()
            return

        # explicit AI: "ai hello"
        if cmd == "ai":
            prompt = line.split(None, 1)[1].strip() if " " in line else ""
            if not prompt:
                self._term_write("usage: ai <message>\n")
                return
            if not self.engine.llm:
                self._term_write("مدل لود نشده — از صفحه مدل‌ها لود کنید.\n")
                return
            self._term_write("AI...\n")
            self.messages.append({"role": "user", "content": prompt})
            self.busy = True
            def aiwork():
                try:
                    stream = self.engine.chat(
                        self._build_messages(),
                        temperature=_safe_float(self.cfg.get("temperature", 0.7), 0.7, 0, 2),
                        max_tokens=_safe_int(self.cfg.get("max_tokens", 1024), 1024, 16, 8192),
                        top_p=_safe_float(self.cfg.get("top_p", 0.9), 0.9, 0, 1),
                        stream=True,
                    )
                    for chunk in stream:
                        if not self.busy:
                            break
                        try:
                            delta = ((chunk.get("choices") or [{}])[0].get("delta") or {})
                            tok = delta.get("content") or ""
                        except Exception:
                            tok = ""
                        if tok:
                            self.after(0, lambda t=tok: self._term_write(t))
                    self.after(0, lambda: self._term_write("\n"))
                except Exception as e:
                    self.after(0, lambda: self._term_write(f"\nerror: {e}\n"))
                finally:
                    self.busy = False
            threading.Thread(target=aiwork, daemon=True).start()
            return

        # Termux-style: any other command → system shell in workspace cwd
        def shwork():
            try:
                res = execute_tool(
                    "shell_run",
                    {"command": line, "cwd": str(getattr(self, "term_cwd", None) or ""), "timeout": 180},
                )
            except Exception as e:
                res = {"ok": False, "error": str(e)}
            out = (res.get("stdout") or res.get("output") or "")
            err = (res.get("stderr") or "")
            if res.get("blocked"):
                err = res.get("error") or "blocked"
            if res.get("error") and not out and not err:
                err = str(res.get("error"))
            parts = []
            if out:
                parts.append(out.rstrip())
            if err:
                parts.append(err.rstrip())
            code = res.get("returncode", res.get("code", "?"))
            sec = res.get("seconds")
            meta = f"[exit {code}" + (f" · {sec}s" if sec is not None else "") + "]"
            if not parts:
                text = meta + "\n"
            else:
                text = "\n".join(parts) + "\n" + meta + "\n"
            def done():
                self._term_write(text)
            self.after(0, done)
        threading.Thread(target=shwork, daemon=True).start()

    def _term_prompt_path(self) -> str:
        try:
            rel = self.term_cwd.relative_to(workspace_dir())
            s = str(rel).replace("\\", "/")
            return "~" if s in (".", "") else "~/" + s
        except Exception:
            return "~"

    def _term_hist_up(self, event=None):
        if not self.term_history:
            return "break"
        if self.term_hist_idx < 0:
            self.term_hist_idx = len(self.term_history) - 1
        else:
            self.term_hist_idx = max(0, self.term_hist_idx - 1)
        self.term_in.delete(0, "end")
        self.term_in.insert(0, self.term_history[self.term_hist_idx])
        return "break"

    def _term_hist_down(self, event=None):
        if not self.term_history or self.term_hist_idx < 0:
            return "break"
        self.term_hist_idx += 1
        self.term_in.delete(0, "end")
        if self.term_hist_idx >= len(self.term_history):
            self.term_hist_idx = -1
            return "break"
        self.term_in.insert(0, self.term_history[self.term_hist_idx])
        return "break"

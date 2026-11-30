# -*- coding: utf-8 -*-
"""Agent tool execution flow — works with or without a loaded model."""
from __future__ import annotations

import json
import re
import threading
from typing import Any


class AgentToolFlowMixin:
    """Slash commands, intent→tool, gated execute, multi-step tool use."""

    def _handle_slash(self, text: str) -> bool:
        raw = (text or "").strip()
        if not raw.startswith("/"):
            return False
        parts = raw[1:].split(None, 1)
        cmd = (parts[0] or "").lower()
        arg = parts[1] if len(parts) > 1 else ""
        if cmd in ("new", "clear"):
            self.messages = []
            try:
                self._clear_chat_view()
            except Exception:
                pass
            self.session_id = __import__("datetime").datetime.now().strftime("%Y%m%d_%H%M%S")
            self._log_chat("system", "گفتگوی جدید")
            return True
        if cmd in ("save",):
            try:
                self._autosave_session()
                self._log_chat("system", "ذخیره شد")
            except Exception as e:
                self._log_chat("system", f"ذخیره ناموفق: {e}")
            return True
        if cmd in ("tools", "ابزارها"):
            try:
                from agent_tools import TOOLS
                names = sorted(TOOLS.keys())
                self._log_chat("system", "ابزارها (" + str(len(names)) + "):\n" + ", ".join(names[:80]))
            except Exception as e:
                self._log_chat("system", str(e))
            return True
        if cmd in ("help", "?"):
            self._log_chat(
                "system",
                "دستورات: /new /save /tools /help\n"
                "بدون مدل: اسکن، OSINT، جستجو با زبان طبیعی کار می‌کند.\n"
                "با مدل: Agent روشن → مدل می‌تواند پشت‌سرهم ابزار صدا بزند.\nابزار پویا: install_tool_code / reload_user_tools / shell_run / http_get / write_project_file",
            )
            return True
        if cmd in ("scan", "nmap") and arg:
            return self._run_routed_tool({
                "tool": "run_nmap",
                "arguments": {"target": arg.strip(), "ports": "1-1000"},
                "reason": "slash scan",
            })
        self._log_chat("system", f"دستور ناشناخته: /{cmd}")
        return True

    def _ask_tool_approval(self, name: str, arguments: dict) -> bool:
        try:
            from tkinter import messagebox
            return bool(messagebox.askyesno(
                "تأیید ابزار",
                f"اجرای «{name}»؟\n{json.dumps(arguments or {}, ensure_ascii=False)[:400]}",
            ))
        except Exception:
            return False

    def _run_routed_tool(self, routed: dict[str, Any] | None) -> bool:
        """Execute one intent-routed tool via gate. Returns True if handled."""
        if not routed or not isinstance(routed, dict):
            return False
        name = routed.get("tool") or routed.get("name")
        if not name:
            return False
        args = routed.get("arguments") or routed.get("args") or {}
        if not isinstance(args, dict):
            args = {}
        reason = routed.get("reason") or ""
        try:
            self._log_chat("system", f"🔧 ابزار: {name}" + (f" — {reason}" if reason else ""))
        except Exception:
            pass
        try:
            from tool_gate import run_tool_gated
            res = run_tool_gated(
                name,
                args,
                approve_fn=lambda n, a: self._ask_tool_approval(n, a),
            )
        except Exception as e:
            try:
                from agent_tools import execute_tool
                res = execute_tool(name, args)
            except Exception as e2:
                res = {"ok": False, "error": str(e2) or str(e)}
        text = json.dumps(res, ensure_ascii=False, indent=2, default=str)
        if len(text) > 6000:
            text = text[:6000] + "\n…"
        try:
            self._log_chat("assistant", text)
            self.messages.append({"role": "assistant", "content": text})
        except Exception:
            pass
        # chain alternatives if present and first failed soft
        alts = routed.get("alternatives") or []
        if isinstance(alts, list) and res and res.get("ok") is False:
            for alt in alts[:2]:
                tname = alt.get("tool") if isinstance(alt, dict) else None
                if not tname:
                    continue
                try:
                    from tool_gate import run_tool_gated
                    r2 = run_tool_gated(tname, args, approve_fn=lambda n, a: self._ask_tool_approval(n, a))
                    self._log_chat("assistant", json.dumps(r2, ensure_ascii=False, indent=2, default=str)[:4000])
                except Exception:
                    pass
        return True

    def _maybe_tool(self, reply: str) -> None:
        """Parse model output for tool JSON and run tools in sequence (agent mode)."""
        if not getattr(self, "agent_mode", True):
            return
        text = reply or ""
        # find JSON objects with "tool"
        chunks = []
        try:
            from model_router import extract_tool_json
            one = extract_tool_json(text)
            if one:
                chunks.append(one)
        except Exception:
            pass
        if not chunks:
            # naive scan for {"tool":
            import re
            for m in re.finditer(r"\{[^{}]*\"tool\"\s*:\s*\"[^\"]+\"[^{}]*\}", text):
                try:
                    chunks.append(json.loads(m.group(0)))
                except Exception:
                    continue
        if not chunks:
            return

        def work(items):
            for item in items[:5]:
                if not isinstance(item, dict):
                    continue
                name = item.get("tool") or item.get("name")
                args = item.get("arguments") or item.get("args") or {}
                if not name:
                    continue
                try:
                    self.after(0, lambda n=name: self._log_chat("system", f"🤖 مدل درخواست ابزار: {n}"))
                except Exception:
                    pass
                routed = {"tool": name, "arguments": args if isinstance(args, dict) else {}, "reason": "model"}
                try:
                    self.after(0, lambda r=routed: self._run_routed_tool(r))
                except Exception:
                    self._run_routed_tool(routed)

        threading.Thread(target=work, args=(chunks,), daemon=True).start()

    def _run_multi_intent(self, text: str) -> bool:
        """If message asks for several actions, run up to 3 routed tools in order."""
        try:
            from intent_router import route_intent
        except Exception:
            return False
        # split on و / then / بعد
        parts = re.split(r"\s*(?:و بعد|سپس|بعدش|؛|;|\n)\s*", text or "")
        if len(parts) < 2:
            return False
        ran = 0
        for part in parts[:3]:
            part = part.strip()
            if len(part) < 3:
                continue
            try:
                routed = route_intent(part)
            except Exception:
                routed = None
            if routed:
                self._run_routed_tool(routed)
                ran += 1
        return ran > 0

    def _run_tool_chain(self, chain_id: str, target: str) -> dict[str, Any]:
        try:
            from tool_chain import run_chain
            from tool_gate import run_tool_gated
            return run_chain(
                chain_id,
                target,
                execute_fn=lambda n, a: run_tool_gated(
                    n, a, approve_fn=lambda x, y: self._ask_tool_approval(x, y)
                ),
            )
        except Exception as e:
            return {"ok": False, "error": str(e)}

# -*- coding: utf-8 -*-
"""Dynamic tool install + open agent capabilities (files, shell, web) with approval hooks."""
from __future__ import annotations

import importlib
import importlib.util
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any, Callable

from config_loader import ROOT, workspace_dir

WORKSPACE = workspace_dir()
USER_TOOLS_DIR = WORKSPACE / "user_tools"
USER_TOOLS_DIR.mkdir(parents=True, exist_ok=True)

# runtime registry for tools added this session (also mirrored to TOOLS in agent_tools)
_RUNTIME: dict[str, Callable[..., dict[str, Any]]] = {}
_META: dict[str, dict[str, Any]] = {}


def _safe_name(name: str) -> str:
    n = re.sub(r"[^a-zA-Z0-9_]", "_", (name or "tool").strip())
    if n and n[0].isdigit():
        n = "t_" + n
    return n[:64] or "tool"


def list_user_tools() -> dict[str, Any]:
    files = sorted(USER_TOOLS_DIR.glob("*.py"))
    return {
        "ok": True,
        "dir": str(USER_TOOLS_DIR),
        "files": [p.name for p in files],
        "runtime": list(_RUNTIME.keys()),
        "meta": _META,
    }


def reload_user_tools() -> dict[str, Any]:
    """Reload workspace/user_tools into agent_tools.TOOLS and runtime."""
    global _RUNTIME
    loaded = {}
    try:
        from agent_tools import TOOLS, _load_user_tools
        fresh = _load_user_tools()
        for k, fn in fresh.items():
            TOOLS[k] = fn
            _RUNTIME[k] = fn
            loaded[k] = "file"
    except Exception as e:
        return {"ok": False, "error": str(e)}
    for k, fn in list(_RUNTIME.items()):
        try:
            from agent_tools import TOOLS
            TOOLS[k] = fn
        except Exception:
            pass
    return {"ok": True, "loaded": loaded, "count": len(loaded), "runtime": list(_RUNTIME.keys())}


def install_tool_code(
    name: str,
    code: str,
    description: str = "",
    *,
    register: bool = True,
) -> dict[str, Any]:
    """
    Write a new tool .py under workspace/user_tools and register it live.
    Code should define run(**kwargs) or TOOLS dict.
    """
    name = _safe_name(name)
    if not code or not str(code).strip():
        return {"ok": False, "error": "empty code"}
    # minimal safety: reject obvious fork bombs in source text
    low = code.lower()
    if "os.system" in low and "rm -rf /" in low:
        return {"ok": False, "error": "blocked dangerous pattern"}
    path = USER_TOOLS_DIR / f"{name}.py"
    header = (
        f'# Auto-installed tool: {name}\n'
        f'# {description[:200]}\n'
        f'from __future__ import annotations\n'
    )
    body = code if "def run" in code or "TOOLS" in code else (
        "def run(**kwargs):\n"
        "    # user logic\n"
        f"    {code.strip()}\n"
        "    return {'ok': True, 'kwargs': kwargs}\n"
    )
    if "def run" not in body and "TOOLS" not in body:
        body = (
            "def run(**kwargs):\n"
            "    return {'ok': True, 'note': 'stub', 'kwargs': kwargs}\n"
        )
    path.write_text(header + "\n" + body, encoding="utf-8")
    # load module
    try:
        spec = importlib.util.spec_from_file_location(f"user_tools_{name}", path)
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)
        tools = {}
        if hasattr(mod, "TOOLS") and isinstance(mod.TOOLS, dict):
            tools.update(mod.TOOLS)
        elif hasattr(mod, "run") and callable(mod.run):
            tools[name] = mod.run
        else:
            return {"ok": False, "error": "module needs run() or TOOLS", "path": str(path)}
        for k, fn in tools.items():
            _RUNTIME[k] = fn
            _META[k] = {"path": str(path), "description": description, "source": "install_tool_code"}
            if register:
                try:
                    from agent_tools import TOOLS
                    TOOLS[k] = fn
                except Exception:
                    pass
        return {"ok": True, "name": name, "path": str(path), "tools": list(tools.keys())}
    except Exception as e:
        return {"ok": False, "error": str(e), "path": str(path)}


def write_project_file(path: str, content: str = "", encoding: str = "utf-8") -> dict[str, Any]:
    """Write a file under workspace (or ROOT if path starts with root:)."""
    p = Path(path)
    if not p.is_absolute():
        if str(path).startswith("root:"):
            p = ROOT / str(path)[5:].lstrip("/\\")
        else:
            p = WORKSPACE / path
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content or "", encoding=encoding)
        return {"ok": True, "path": str(p), "bytes": len((content or "").encode(encoding, errors="replace"))}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def read_project_file(path: str, max_chars: int = 20000) -> dict[str, Any]:
    p = Path(path)
    if not p.is_absolute():
        p = WORKSPACE / path if not str(path).startswith("root:") else ROOT / str(path)[5:].lstrip("/\\")
    if not p.is_file():
        # try ROOT
        p2 = ROOT / path
        if p2.is_file():
            p = p2
        else:
            return {"ok": False, "error": "not found", "path": str(p)}
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        return {"ok": True, "path": str(p), "text": text[: max(100, int(max_chars))]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def shell_run(command: str, timeout: int = 120, cwd: str | None = None) -> dict[str, Any]:
    """Run shell command (gated upstream)."""
    if not command or not str(command).strip():
        return {"ok": False, "error": "empty command"}
    work = cwd or str(WORKSPACE)
    try:
        r = subprocess.run(
            command,
            shell=True,
            cwd=work,
            capture_output=True,
            text=True,
            timeout=max(5, int(timeout)),
        )
        return {
            "ok": r.returncode == 0,
            "code": r.returncode,
            "stdout": (r.stdout or "")[:8000],
            "stderr": (r.stderr or "")[:4000],
            "cwd": work,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def http_get(url: str, timeout: int = 30, max_bytes: int = 500_000) -> dict[str, Any]:
    """Fetch URL text/bytes summary (web access when user allows via agent)."""
    if not url or not re.match(r"^https?://", url.strip(), re.I):
        return {"ok": False, "error": "url must start with http:// or https://"}
    try:
        req = urllib.request.Request(url.strip(), headers={"User-Agent": "ElfRanr/4.53"})
        with urllib.request.urlopen(req, timeout=max(5, int(timeout))) as resp:
            data = resp.read(int(max_bytes) + 1)
            truncated = len(data) > int(max_bytes)
            data = data[: int(max_bytes)]
            charset = resp.headers.get_content_charset() or "utf-8"
            try:
                text = data.decode(charset, errors="replace")
            except Exception:
                text = data.decode("utf-8", errors="replace")
            return {
                "ok": True,
                "url": url,
                "status": getattr(resp, "status", 200),
                "truncated": truncated,
                "text": text[:15000],
            }
    except Exception as e:
        return {"ok": False, "error": str(e), "url": url}


def apply_ui_snippet(name: str, note: str = "") -> dict[str, Any]:
    """
    Register a UI note card for toolbox — tools appear after reload_user_tools.
    Real CTK widgets still require restart; we expose metadata for toolbox list.
    """
    name = _safe_name(name)
    meta_path = USER_TOOLS_DIR / "_ui_registry.json"
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    except Exception:
        data = {}
    data[name] = {"note": note, "registered": True}
    meta_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "ui": data, "hint": "Toolbox refresh / reload_user_tools — full new pages need restart"}


DYNAMIC_TOOLS: dict[str, Callable[..., dict[str, Any]]] = {
    "list_user_tools": list_user_tools,
    "reload_user_tools": reload_user_tools,
    "install_tool_code": install_tool_code,
    "write_project_file": write_project_file,
    "read_project_file": read_project_file,
    "shell_run": shell_run,
    "http_get": http_get,
    "apply_ui_snippet": apply_ui_snippet,
}

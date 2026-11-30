# -*- coding: utf-8 -*-
"""
Mandatory first-run / repair setup for Elf Ranr.

Installs required Python packages, seeds paths, optional security tools,
Argos language packs (best-effort), and Win7 server flags.

Designed to be called from SETUP.bat / FirstRun / post-install.
Exit code 0 even on partial optional failures so GUI can still start;
required packages failure returns non-zero.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = Path(sys.executable)


def _log(msg: str) -> None:
    print(msg, flush=True)
    try:
        log = ROOT / "logs" / "mandatory_setup.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass


def _pip(pkgs: list[str], required: bool = True) -> bool:
    cmd = [str(PY), "-m", "pip", "install", "--upgrade", "--no-warn-script-location", *pkgs]
    _log("PIP: " + " ".join(pkgs))
    try:
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            _log((r.stderr or r.stdout or "")[-1500:])
            return not required
        return True
    except Exception as e:
        _log(f"pip error: {e}")
        return not required


def _is_legacy() -> bool:
    if sys.platform.startswith("win"):
        try:
            v = sys.getwindowsversion()
            return (v.major, v.minor) <= (6, 1)
        except Exception:
            pass
    p = ROOT / "profiles" / "os_class.txt"
    if p.is_file() and "legacy" in p.read_text(encoding="utf-8", errors="ignore").lower():
        return True
    return False


def ensure_dirs() -> None:
    for rel in (
        "models", "bin", "tools", "logs", "workspace", "profiles",
        "profiles/argos_packages", "books", "dataset",
    ):
        (ROOT / rel).mkdir(parents=True, exist_ok=True)
    _log("dirs ok")


def ensure_win7_server_flag() -> None:
    if not _is_legacy():
        return
    flag = ROOT / "profiles" / "use_server.flag"
    if not flag.exists():
        flag.write_text("", encoding="utf-8")
        _log("created profiles/use_server.flag (Win7)")


def ensure_whitelist() -> None:
    p = ROOT / "workspace" / "pentest_whitelist.json"
    if not p.is_file():
        p.write_text(
            '{\n  "targets": ["127.0.0.1", "localhost", "::1"]\n}\n',
            encoding="utf-8",
        )
        _log("whitelist seeded")


def install_required_python() -> bool:
    """Core packages required for GUI + tools."""
    req = ROOT / ("requirements-win7.txt" if _is_legacy() else "requirements-core.txt")
    if req.is_file():
        ok = _pip(["-r", str(req)], required=True)
    else:
        required = [
            "customtkinter>=5.2.0",
            "requests>=2.28.0",
            "psutil>=5.9.0",
            "Pillow>=9.0.0",
            "numpy>=1.23.0",
            "pypdf>=3.0.0",
        ]
        ok = _pip(required, required=True)
    try:
        import tkinter  # noqa: F401
        _log("tkinter OK")
    except Exception as e:
        _log(f"CRITICAL: tkinter missing: {e}")
        ok = False
    return ok

    # fallback list:

    """Core packages required for GUI + tools."""
    required = [
        "customtkinter>=5.2.0",
        "requests>=2.28.0",
        "psutil>=5.9.0",
        "Pillow>=9.0.0",
        "numpy>=1.23.0",
        "pypdf>=3.0.0",
    ]
    ok = _pip(required, required=True)
    # tkinter is stdlib — just probe
    try:
        import tkinter  # noqa: F401
        _log("tkinter OK")
    except Exception as e:
        _log(f"CRITICAL: tkinter missing: {e}")
        ok = False
    return ok


def install_optional_python() -> None:
    legacy = _is_legacy()
    if legacy:
        _log("legacy OS: skip llama-cpp-python / torch (use llama-server.exe)")
        return
    # Win10/11: prefer modern llama-cpp first (GGUF in-process)
    modern = ROOT / "requirements-modern.txt"
    if modern.is_file():
        _log("install requirements-modern.txt (Win10/11 + llama-cpp)")
        _pip(["-r", str(modern)], required=False)
    else:
        _pip(["llama-cpp-python>=0.2.90"], required=False)
    try:
        import llama_cpp  # noqa: F401
        _log(f"llama_cpp OK version={getattr(llama_cpp, '__version__', '?')}")
    except Exception as e:
        _log(f"llama_cpp not available yet: {e}")
    opt = ROOT / "requirements-optional.txt"
    if opt.is_file():
        # extras beyond llama (torch etc.) — soft
        _pip(["-r", str(opt)], required=False)
    # Argos on modern Python only (wheels)
    if sys.version_info >= (3, 10):
        _pip(["argostranslate>=1.9.0"], required=False)
    _pip(["fastapi", "uvicorn", "pydantic>=2.0"], required=False)


def install_argos_packs() -> None:
    script = ROOT / "scripts" / "download_argos_packages.py"
    if not script.is_file():
        _log("argos download script missing")
        return
    try:
        r = subprocess.run([str(PY), str(script)], cwd=str(ROOT), timeout=900)
        _log(f"argos packs exit={r.returncode}")
    except Exception as e:
        _log(f"argos packs: {e}")


def bootstrap_security_tools() -> None:
    try:
        sys.path.insert(0, str(ROOT / "scripts" / "python"))
        from tools_bootstrap import tools_auto_install
        res = tools_auto_install(confirm=True)
        _log(f"tools_auto_install: {res.get('ok')} {list(res.keys())[:8]}")
    except Exception as e:
        _log(f"tools bootstrap: {e}")


def _write_ok_marker() -> None:
    try:
        p = ROOT / "profiles" / "setup_ok.flag"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("ok\n", encoding="utf-8")
    except Exception:
        pass


def main() -> int:
    _log("=== mandatory_setup start ===")
    ensure_dirs()
    ensure_win7_server_flag()
    ensure_whitelist()
    core_ok = install_required_python()
    install_optional_python()
    install_argos_packs()
    bootstrap_security_tools()
    _log("=== mandatory_setup done ===")
    return 0 if core_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

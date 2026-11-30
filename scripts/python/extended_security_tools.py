# -*- coding: utf-8 -*-
"""
Extended security / fuzz / mobile / AI-pentest tool wrappers.
Authorized lab use only. All network/offensive calls should go through tool_gate.
Structured JSON output for LLM + GUI toolbox.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

from config_loader import ROOT, workspace_dir

TOOLS_DIR = ROOT / "tools"
BIN_DIR = ROOT / "bin"
WS = workspace_dir()


def _which(names: list[str]) -> str | None:
    for n in names:
        p = shutil.which(n)
        if p:
            return p
        for base in (TOOLS_DIR, BIN_DIR, TOOLS_DIR / n.split(".")[0]):
            cand = base / n if base.is_dir() else None
            if cand and cand.is_file():
                return str(cand)
            # nested
            if base.is_dir():
                hits = list(base.rglob(n))
                if hits:
                    return str(hits[0])
    return None


def _run(cmd: list[str], timeout: int = 120, cwd: str | None = None) -> dict[str, Any]:
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=max(5, int(timeout)),
            cwd=cwd or str(WS),
            shell=False,
        )
        return {
            "ok": r.returncode == 0,
            "code": r.returncode,
            "stdout": (r.stdout or "")[:12000],
            "stderr": (r.stderr or "")[:4000],
            "cmd": cmd,
        }
    except FileNotFoundError:
        return {"ok": False, "error": "binary not found", "cmd": cmd}
    except Exception as e:
        return {"ok": False, "error": str(e), "cmd": cmd}


def _missing(tool: str, hint: str, bins: list[str]) -> dict[str, Any]:
    return {
        "ok": False,
        "tool": tool,
        "error": "binary_not_installed",
        "hint": hint,
        "expected_binaries": bins,
        "install_paths": [str(TOOLS_DIR / tool), str(BIN_DIR)],
    }


def _gate_local(target: str = "127.0.0.1") -> dict[str, Any] | None:
    try:
        from tool_gate import whitelist_check
        # optional — caller may use run_tool_gated
        return None
    except Exception:
        return None


# ---------- Fuzzers ----------
def run_winafl(
    target_exe: str = "",
    in_dir: str = "",
    out_dir: str = "",
    timeout: int = 60,
    extra_args: str = "",
) -> dict[str, Any]:
    """WinAFL / afl-fuzz for Windows targets (lab)."""
    exe = _which(["afl-fuzz.exe", "afl-fuzz", "winafl.exe"])
    if not exe:
        return _missing("winafl", "Place WinAFL/afl-fuzz under tools/winafl/", ["afl-fuzz.exe"])
    out = out_dir or str(WS / "fuzz" / "winafl")
    ind = in_dir or str(WS / "fuzz" / "seeds")
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(ind).mkdir(parents=True, exist_ok=True)
    cmd = [exe, "-i", ind, "-o", out]
    if target_exe:
        cmd += ["--", target_exe]
    if extra_args:
        cmd += extra_args.split()
    return {"tool": "winafl", **_run(cmd, timeout=timeout)}


def run_honggfuzz(
    target_exe: str = "",
    input_dir: str = "",
    timeout: int = 60,
) -> dict[str, Any]:
    """Honggfuzz coverage-guided fuzzer."""
    exe = _which(["honggfuzz", "honggfuzz.exe"])
    if not exe:
        return _missing("honggfuzz", "Install honggfuzz; put binary in tools/honggfuzz/", ["honggfuzz"])
    ind = input_dir or str(WS / "fuzz" / "seeds")
    Path(ind).mkdir(parents=True, exist_ok=True)
    cmd = [exe, "-i", ind, "--"]
    if target_exe:
        cmd.append(target_exe)
    return {"tool": "honggfuzz", **_run(cmd, timeout=timeout)}


def run_aflpp(
    target_exe: str = "",
    in_dir: str = "",
    out_dir: str = "",
    timeout: int = 60,
    qemu: bool = False,
) -> dict[str, Any]:
    """AFL++ (afl-fuzz)."""
    exe = _which(["afl-fuzz", "afl-fuzz.exe"])
    if not exe:
        return _missing("aflpp", "Install AFL++; binary afl-fuzz in PATH or tools/aflpp/", ["afl-fuzz"])
    out = out_dir or str(WS / "fuzz" / "aflpp")
    ind = in_dir or str(WS / "fuzz" / "seeds")
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(ind).mkdir(parents=True, exist_ok=True)
    cmd = [exe, "-i", ind, "-o", out]
    if qemu:
        cmd.append("-Q")
    if target_exe:
        cmd += ["--", target_exe]
    return {"tool": "aflpp", **_run(cmd, timeout=timeout)}


def run_libfuzzer(
    harness: str = "",
    corpus: str = "",
    timeout: int = 60,
) -> dict[str, Any]:
    """libFuzzer-style harness runner (execute user harness binary)."""
    if not harness:
        return {"ok": False, "error": "harness path required (compiled libFuzzer binary)"}
    h = Path(harness)
    if not h.is_file():
        return {"ok": False, "error": f"harness not found: {harness}"}
    corp = corpus or str(WS / "fuzz" / "corpus")
    Path(corp).mkdir(parents=True, exist_ok=True)
    return {"tool": "libfuzzer", **_run([str(h), corp], timeout=timeout)}


def run_syzkaller(action: str = "version", config: str = "", timeout: int = 60) -> dict[str, Any]:
    """Syzkaller kernel fuzzer helper (syzygy/syz-manager if present)."""
    exe = _which(["syz-manager", "syz-manager.exe", "syzkaller"])
    if not exe:
        return _missing(
            "syzkaller",
            "Syzkaller is complex (Linux VM). Install upstream; place syz-manager in tools/syzkaller/",
            ["syz-manager"],
        )
    if action == "version" or not config:
        return {"tool": "syzkaller", **_run([exe, "-help"], timeout=15)}
    return {"tool": "syzkaller", **_run([exe, "-config", config], timeout=timeout)}


def run_iospy(action: str = "help", timeout: int = 30) -> dict[str, Any]:
    """IoSpy IOCTL discovery (Windows driver research lab)."""
    exe = _which(["IoSpy.exe", "iospy.exe", "IoSpy"])
    if not exe:
        return _missing("iospy", "Place IoSpy.exe under tools/iospy/", ["IoSpy.exe"])
    return {"tool": "iospy", **_run([exe], timeout=timeout)}


def run_ioattack(target: str = "", timeout: int = 30) -> dict[str, Any]:
    """IoAttack companion to IoSpy (lab only)."""
    exe = _which(["IoAttack.exe", "ioattack.exe", "IoAttack"])
    if not exe:
        return _missing("ioattack", "Place IoAttack.exe under tools/ioattack/", ["IoAttack.exe"])
    cmd = [exe]
    if target:
        cmd.append(target)
    return {"tool": "ioattack", **_run(cmd, timeout=timeout)}


# ---------- Mobile ----------
def run_apktool(apk: str = "", action: str = "d", out_dir: str = "", timeout: int = 120) -> dict[str, Any]:
    """Apktool decode/build APK."""
    exe = _which(["apktool", "apktool.bat", "apktool.jar"])
    if not exe:
        return _missing("apktool", "Install apktool; tools/apktool/apktool.bat", ["apktool.bat", "apktool"])
    if not apk:
        return {"ok": False, "tool": "apktool", "error": "apk path required"}
    out = out_dir or str(WS / "mobile" / "apktool_out")
    Path(out).mkdir(parents=True, exist_ok=True)
    if exe.endswith(".jar"):
        cmd = ["java", "-jar", exe, action, apk, "-o", out]
    else:
        cmd = [exe, action, apk, "-o", out]
    return {"tool": "apktool", **_run(cmd, timeout=timeout)}


def run_jadx(apk: str = "", out_dir: str = "", timeout: int = 180) -> dict[str, Any]:
    """JADX decompiler."""
    exe = _which(["jadx", "jadx.bat", "jadx-gui.bat"])
    if not exe:
        return _missing("jadx", "Install JADX; tools/jadx/bin/jadx", ["jadx", "jadx.bat"])
    if not apk:
        return {"ok": False, "error": "apk path required"}
    out = out_dir or str(WS / "mobile" / "jadx_out")
    Path(out).mkdir(parents=True, exist_ok=True)
    return {"tool": "jadx", **_run([exe, "-d", out, apk], timeout=timeout)}


def run_drozer(command: str = "list", timeout: int = 60) -> dict[str, Any]:
    """Drozer Android assessment (requires agent on device)."""
    exe = _which(["drozer", "drozer.bat"])
    if not exe:
        return _missing("drozer", "pip/install drozer; console on PATH", ["drozer"])
    cmd = [exe, "console", "connect"] if command == "connect" else [exe, "console", "connect", "-c", command]
    return {"tool": "drozer", **_run(cmd, timeout=timeout)}


def run_mobsf_ext(action: str = "status", server: str = "http://127.0.0.1:8000") -> dict[str, Any]:
    try:
        from security_suite_tools import run_mobsf
        return run_mobsf(action=action, server=server)
    except Exception as e:
        return {"ok": False, "error": str(e), "tool": "mobsf"}


def run_frida_ext(action: str = "version", target: str = "", script: str = "") -> dict[str, Any]:
    try:
        from security_suite_tools import run_frida
        return run_frida(action=action, target=target, script=script)
    except Exception as e:
        return {"ok": False, "error": str(e), "tool": "frida"}


# ---------- Windows post-ex / debug (lab) ----------
def run_mimikatz_ext(action: str = "version", script: str = "") -> dict[str, Any]:
    try:
        from redteam_lab_tools import run_mimikatz
        return run_mimikatz(action=action, script=script)
    except Exception as e:
        return {"ok": False, "error": str(e), "tool": "mimikatz"}


def run_netexec_ext(target: str = "127.0.0.1", protocol: str = "smb", **kw) -> dict[str, Any]:
    try:
        from redteam_lab_tools import run_netexec
        return run_netexec(target=target, protocol=protocol, **kw)
    except Exception as e:
        return {"ok": False, "error": str(e), "tool": "netexec"}


def run_ghostpack(tool: str = "Rubeus", args: str = "", timeout: int = 60) -> dict[str, Any]:
    """GhostPack suite member (Rubeus, Seatbelt, …) if present under tools/ghostpack/."""
    name = tool if tool.lower().endswith(".exe") else f"{tool}.exe"
    exe = _which([name, f"GhostPack/{name}"])
    if not exe:
        found = list((TOOLS_DIR / "ghostpack").rglob("*.exe")) if (TOOLS_DIR / "ghostpack").is_dir() else []
        return {
            **_missing("ghostpack", "Clone GhostPack release EXEs into tools/ghostpack/", [name]),
            "found_under_tools": [str(p.name) for p in found[:20]],
        }
    cmd = [exe] + (args.split() if args else [])
    return {"tool": "ghostpack", "member": tool, **_run(cmd, timeout=timeout)}


def run_powersploit(script: str = "", timeout: int = 60) -> dict[str, Any]:
    """Run a PowerSploit script via powershell (lab)."""
    if not script:
        return {"ok": False, "error": "script path required"}
    ps = _which(["powershell.exe", "pwsh"]) or "powershell"
    return {
        "tool": "powersploit",
        **_run([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script], timeout=timeout),
    }


def run_x64dbg(action: str = "path") -> dict[str, Any]:
    """Locate x64dbg / WinDbg."""
    x64 = _which(["x64dbg.exe", "x96dbg.exe"])
    windbg = _which(["windbg.exe", "WinDbgX.exe"])
    return {
        "ok": bool(x64 or windbg),
        "tool": "x64dbg_windbg",
        "x64dbg": x64,
        "windbg": windbg,
        "hint": "Install x64dbg or WinDbg and ensure on PATH or tools/",
    }


# ---------- AI / platform style (MCP, frameworks) ----------
def run_generic_cli(
    tool_id: str,
    binaries: list[str],
    args: str = "",
    timeout: int = 60,
    hint: str = "",
) -> dict[str, Any]:
    exe = _which(binaries)
    if not exe:
        return _missing(tool_id, hint or f"Place {tool_id} under tools/{tool_id}/", binaries)
    cmd = [exe] + (args.split() if args else ["--help"])
    return {"tool": tool_id, **_run(cmd, timeout=timeout)}


def run_nightowl(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("nightowl", ["nightowl", "nightowl.exe", "NightOwl"], args, timeout, "NightOwl CLI in tools/nightowl/")


def run_pocmap(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("pocmap", ["pocmap", "pocmap.exe", "PocMap"], args, timeout, "PocMap in tools/pocmap/")


def run_mobile_security_mcp(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli(
        "mobile_security_mcp",
        ["mobile-security-mcp", "mcp-mobile"],
        args,
        timeout,
        "Install mobile-security-mcp package/CLI",
    )


def run_deepzero(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("deepzero", ["deepzero", "DeepZero.exe"], args, timeout, "DeepZero binary in tools/deepzero/")


def run_aardvark(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("aardvark", ["aardvark", "aardvark.exe"], args, timeout, "AARDVARK in tools/aardvark/")


def run_pentagi(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("pentagi", ["pentagi", "pentagi.exe"], args, timeout, "PentAGI CLI in tools/pentagi/")


def run_darkmoon(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("darkmoon", ["darkmoon", "darkmoon.exe"], args, timeout, "Darkmoon in tools/darkmoon/")


def run_pentest_swarm_ai(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli(
        "pentest_swarm_ai",
        ["pentest-swarm", "pentest-swarm-ai"],
        args,
        timeout,
        "Pentest-Swarm-AI entrypoint in tools/",
    )


def run_hexstrike_ai(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("hexstrike_ai", ["hexstrike", "hexstrike-ai"], args, timeout, "HexStrike AI CLI in tools/")


def run_pentestmcp(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("pentestmcp", ["pentestmcp", "pentest-mcp"], args, timeout, "pentestMCP server/CLI")


def run_pwnrm(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("pwnrm", ["pwnrm", "pwnrm.exe"], args, timeout, "pwnrm in tools/pwnrm/")


def run_secenvy(args: str = "--help", timeout: int = 60) -> dict[str, Any]:
    return run_generic_cli("secenvy", ["secenvY", "secenvy", "secenvy.exe"], args, timeout, "secenvY in tools/")


def extended_security_status() -> dict[str, Any]:
    """Matrix: which extended tools have binaries on this machine."""
    checks = {
        "winafl": ["afl-fuzz.exe", "afl-fuzz"],
        "honggfuzz": ["honggfuzz", "honggfuzz.exe"],
        "aflpp": ["afl-fuzz", "afl-fuzz.exe"],
        "syzkaller": ["syz-manager"],
        "iospy": ["IoSpy.exe"],
        "ioattack": ["IoAttack.exe"],
        "apktool": ["apktool", "apktool.bat"],
        "jadx": ["jadx", "jadx.bat"],
        "drozer": ["drozer"],
        "frida": ["frida", "frida.exe"],
        "mobsf": [],  # HTTP service
        "mimikatz": ["mimikatz.exe"],
        "netexec": ["nxc", "netexec", "crackmapexec"],
        "ghostpack": ["Rubeus.exe"],
        "x64dbg": ["x64dbg.exe"],
        "nightowl": ["nightowl", "nightowl.exe"],
        "pocmap": ["pocmap"],
        "deepzero": ["deepzero"],
        "aardvark": ["aardvark"],
        "pentagi": ["pentagi"],
        "darkmoon": ["darkmoon"],
        "hexstrike": ["hexstrike"],
        "pentestmcp": ["pentestmcp"],
        "pwnrm": ["pwnrm"],
        "secenvy": ["secenvY", "secenvy"],
    }
    rows = {}
    for k, bins in checks.items():
        if not bins:
            rows[k] = {"present": None, "note": "service or optional"}
        else:
            p = _which(bins)
            rows[k] = {"present": bool(p), "path": p}
    return {"ok": True, "tools": rows, "tools_dir": str(TOOLS_DIR)}


EXTENDED_SECURITY_TOOLS: dict[str, Callable[..., dict[str, Any]]] = {
    "run_winafl": run_winafl,
    "run_honggfuzz": run_honggfuzz,
    "run_aflpp": run_aflpp,
    "run_libfuzzer": run_libfuzzer,
    "run_syzkaller": run_syzkaller,
    "run_iospy": run_iospy,
    "run_ioattack": run_ioattack,
    "run_apktool": run_apktool,
    "run_jadx": run_jadx,
    "run_drozer": run_drozer,
    "run_mobsf_ext": run_mobsf_ext,
    "run_frida_ext": run_frida_ext,
    "run_mimikatz_ext": run_mimikatz_ext,
    "run_netexec_ext": run_netexec_ext,
    "run_ghostpack": run_ghostpack,
    "run_powersploit": run_powersploit,
    "run_x64dbg": run_x64dbg,
    "run_nightowl": run_nightowl,
    "run_pocmap": run_pocmap,
    "run_mobile_security_mcp": run_mobile_security_mcp,
    "run_deepzero": run_deepzero,
    "run_aardvark": run_aardvark,
    "run_pentagi": run_pentagi,
    "run_darkmoon": run_darkmoon,
    "run_pentest_swarm_ai": run_pentest_swarm_ai,
    "run_hexstrike_ai": run_hexstrike_ai,
    "run_pentestmcp": run_pentestmcp,
    "run_pwnrm": run_pwnrm,
    "run_secenvy": run_secenvy,
    "extended_security_status": extended_security_status,
}

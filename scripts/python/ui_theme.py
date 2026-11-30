# -*- coding: utf-8 -*-
"""Shared UI theme — single source for colors/fonts helpers."""
from __future__ import annotations
from typing import Any, Callable

DEFAULT_UI: dict[str, str] = {
    "bg": "#030712",
    "panel": "#0b1220",
    "panel2": "#111827",
    "card": "#151c2c",
    "card_hover": "#1e293b",
    "border": "#334155",
    "border_soft": "#1e293b",
    "text": "#f8fafc",
    "muted": "#94a3b8",
    "accent": "#a3e635",
    "accent2": "#38bdf8",
    "accent3": "#c084fc",
    "danger": "#fb7185",
    "ok": "#4ade80",
    "warn": "#fbbf24",
    "nav_active": "#1e3a5f",
    "nav_hover": "#1e293b",
    "text_dim": "#cbd5e1",
    "user_bubble": "#1e3a5f",
    "asst_bubble": "#0f172a",
    "system": "#64748b",
    "input_bg": "#0f172a",
}

_UI: dict[str, str] = dict(DEFAULT_UI)
_font: Callable[..., Any] | None = None


def bind_theme(ui_dict: dict | None, font_fn=None) -> None:
    global _UI, _font
    if ui_dict:
        _UI = {**DEFAULT_UI, **ui_dict}
    if font_fn is not None:
        _font = font_fn


def ui(key: str, default: str | None = None) -> str:
    if default is None:
        default = DEFAULT_UI.get(key, "#151c2c")
    return _UI.get(key, default)


def font(*args, **kwargs):
    if _font:
        return _font(*args, **kwargs)
    try:
        import customtkinter as ctk
        return ctk.CTkFont(*args, **kwargs)
    except Exception:
        return None

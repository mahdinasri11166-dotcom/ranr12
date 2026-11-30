# -*- coding: utf-8 -*-
"""Re-export shared theme."""
from __future__ import annotations
try:
    from ui_theme import DEFAULT_UI, bind_theme, ui, font
except Exception:
    DEFAULT_UI = {}
    def bind_theme(*a, **k): pass
    def ui(k, d="#151c2c"): return d
    def font(*a, **k): return None

# -*- coding: utf-8 -*-
"""Bridge to hub_bootstrap."""
from __future__ import annotations
try:
    from hub_bootstrap import read_version, bind_all_ui, load_mixins, safe_int, safe_float
except Exception:
    def read_version(): return "0"
    def bind_all_ui(*a, **k): pass
    def load_mixins(): return ()
    def safe_int(v, d=0, lo=None, hi=None): return d
    def safe_float(v, d=0.0, lo=None, hi=None): return d

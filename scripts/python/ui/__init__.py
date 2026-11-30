# -*- coding: utf-8 -*-
"""UI package — soft imports for mixins (fail-safe)."""
from __future__ import annotations

_PAGE_MIXINS = (
    ("ui.pages.hub_pages", "HubPagesMixin"),
    ("ui.pages.terminal_flow", "TerminalFlowMixin"),
    ("ui.pages.sessions_flow", "SessionsFlowMixin"),
    ("ui.pages.agent_commands", "AgentCommandsMixin"),
    ("ui.pages.win7_helpers", "Win7HelpersMixin"),
    ("ui.pages.tools_dialogs", "ToolsDialogsMixin"),
    ("ui.pages.router_ui", "RouterUIMixin"),
    ("ui.pages.agent_tool_flow", "AgentToolFlowMixin"),
)

_CORE_MIXINS = (
    ("security_tools", "SecurityToolsMixin"),
    ("osint_ui", "OsintUIMixin"),
    ("doctor_ui", "DoctorUIMixin"),
    ("agent_ui", "AgentUIMixin"),
    ("git_ui", "GitUIMixin"),
    ("settings_ui", "SettingsUIMixin"),
    ("models_ui", "ModelsUIMixin"),
    ("chat_ui", "ChatUIMixin"),
)


def load_ui_mixins():
    out = []
    for mod, cls in _CORE_MIXINS + _PAGE_MIXINS:
        try:
            m = __import__(mod, fromlist=[cls])
            out.append(getattr(m, cls))
        except Exception:
            continue
    return out

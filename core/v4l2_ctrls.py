# v4l2_ctrls.py
"""
Utility module for querying and parsing V4L2 controls.

Copyright (c) 2026 Zhehao Lu
All rights reserved.

This source code may not be copied, modified, distributed, or used
without explicit written permission from the author.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from typing import List, Optional


# ----------------------------
# Data model
# ----------------------------

@dataclass(frozen=True)
class CtrlGroup:
    name: str


@dataclass(frozen=True)
class CtrlDef:
    name: str
    ctrl_type: str
    group: CtrlGroup

    minimum: Optional[int] = None
    maximum: Optional[int] = None
    step: Optional[int] = None
    default: Optional[int] = None

    menu: Optional[list[tuple[int, str]]] = None
    flags: frozenset[str] = frozenset()


@dataclass
class CtrlState:
    value: Optional[str] = None


@dataclass
class Ctrl:
    definition: CtrlDef
    state: CtrlState


# ----------------------------
# Shell
# ----------------------------

def sh(cmd: List[str]) -> str:
    return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)


def list_ctrls_menus(dev: str) -> str:
    return sh(["v4l2-ctl", "-d", dev, "--list-ctrls-menus"])


# ----------------------------
# Parsing
# ----------------------------

CTRL_RE = re.compile(
    r"^\s*(?P<name>\w+)\s+0x[0-9a-f]+\s+\((?P<type>\w+)\)\s*:\s*(?P<rest>.*)$"
)

KV_RE = re.compile(r"(\w+)=([^ ,]+)")
MENU_RE = re.compile(r"^\s*(?P<idx>\d+):\s+(?P<label>.+)$")


def parse_ctrls(text: str) -> List[Ctrl]:
    """
    Parse output of v4l2-ctl --list-ctrls-menus
    """

    ctrls: List[Ctrl] = []
    current_group: Optional[CtrlGroup] = None
    current_ctrl: Optional[Ctrl] = None

    for line in text.splitlines():
        line = line.rstrip()

        if not line.strip():
            continue

        # Group header (e.g. "User Controls")
        if not line.startswith(" ") and not line.startswith("\t"):
            current_group = CtrlGroup(name=line.strip())
            continue

        # Control definition line
        m = CTRL_RE.match(line)
        if m:
            name = m.group("name")
            ctrl_type = m.group("type")
            rest = m.group("rest")

            kv = dict(KV_RE.findall(rest))

            flags = frozenset(
                kv.get("flags", "").split(",")
            ) if "flags" in kv else frozenset()

            ctrl_def = CtrlDef(
                name=name,
                ctrl_type=ctrl_type,
                group=current_group or CtrlGroup("Unknown"),
                minimum=int(kv["min"]) if "min" in kv else None,
                maximum=int(kv["max"]) if "max" in kv else None,
                step=int(kv["step"]) if "step" in kv else None,
                default=int(kv["default"]) if "default" in kv else None,
                menu=[] if ctrl_type in ("menu", "intmenu") else None,
                flags=flags,
            )

            ctrl_state = CtrlState(value=kv.get("value"))
            current_ctrl = Ctrl(definition=ctrl_def, state=ctrl_state)
            ctrls.append(current_ctrl)
            continue

        # Menu item lines (for menu controls)
        m = MENU_RE.match(line)
        if m and current_ctrl and current_ctrl.definition.ctrl_type in ("menu", "intmenu"):
            idx = int(m.group("idx"))
            label = m.group("label").strip()

            if current_ctrl.definition.menu is not None:
                current_ctrl.definition.menu.append((idx, label))

    return ctrls


def get_ctrls(dev: str) -> List[Ctrl]:
    text = list_ctrls_menus(dev)
    return parse_ctrls(text)


# ----------------------------
# Set / Get helpers
# ----------------------------

def set_ctrl(dev: str, name: str, value: str | int) -> None:
    sh(["v4l2-ctl", "-d", dev, "-c", f"{name}={value}"])


def get_ctrl(dev: str, name: str) -> str:
    return sh(["v4l2-ctl", "-d", dev, "-C", name]).strip()


SUPPORTED_CTRL_TYPES = {"int", "int64", "bool", "menu", "intmenu", "button", "str"}

def is_control_type_supported(ctrl: Ctrl) -> bool:
    return ctrl.definition.ctrl_type in SUPPORTED_CTRL_TYPES
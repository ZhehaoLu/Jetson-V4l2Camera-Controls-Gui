#!/usr/bin/env python3
# apps/v4l2_ctrls_app.py

"""
Copyright (c) 2026 Zhehao Lu
All rights reserved.

This source code may not be copied, modified, distributed, or used
without explicit written permission from the author.
"""

import os
import sys
import argparse

# allow running without installing as package
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core import v4l2_ctrls


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", required=True, help="/dev/videoX")
    args = ap.parse_args()

    ctrls = v4l2_ctrls.get_ctrls(args.dev)

    current_group = None

    for ctrl in ctrls:
        group = ctrl.definition.group.name
        if group != current_group:
            print(f"\n=== {group} ===")
            current_group = group

        d = ctrl.definition
        s = ctrl.state

        print(f"{d.name} ({d.ctrl_type})")
        print(f"  value:   {s.value}")
        if d.minimum is not None:
            print(f"  range:   {d.minimum} - {d.maximum} step {d.step}")
        if d.default is not None:
            print(f"  default: {d.default}")
        if d.flags:
            print(f"  flags:   {', '.join(d.flags)}")
        if d.menu:
            print("  menu:")
            for idx, label in d.menu:
                print(f"    {idx}: {label}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
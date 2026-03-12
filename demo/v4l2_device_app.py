#!/usr/bin/env python3
# apps/v4l2_device_app.py

"""
Copyright (c) 2026 Zhehao Lu
All rights reserved.

This source code may not be copied, modified, distributed, or used
without explicit written permission from the author.
"""

import os
import sys
import argparse

# Allow running from repo root without packaging
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core.device import V4L2Device


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", help="/dev/videoX")
    args = ap.parse_args()

    if args.dev:
        devs = [args.dev]
    else:
        devs = V4L2Device.list_devices()

    if not devs:
        print("No /dev/video* devices found.")
        return 1

    for path in devs:
        device = V4L2Device(path)

        print(f"\n=== {device.path} ===")

        # Capabilities
        try:
            caps = device.capabilities()
        except Exception as e:
            print(f"Failed to query capabilities: {e}")
            continue

        print("\n-- Capabilities --")
        for fmt in device.formats():
            print(f"[{fmt}]")
            for res in device.resolutions(fmt):
                frs = device.framerates(fmt, res)
                fr_str = ", ".join(fr.frac_str() for fr in frs)
                print(f"  {res.as_str()}: {fr_str}")

        # Controls
        print("\n-- Controls --")
        try:
            ctrls = device.controls()
        except Exception as e:
            print(f"Failed to query controls: {e}")
            continue

        current_group = None
        for ctrl in ctrls:
            group = ctrl.definition.group.name
            if group != current_group:
                print(f"\n[{group}]")
                current_group = group

            d = ctrl.definition
            s = ctrl.state

            print(f"  {d.name} ({d.ctrl_type}) = {s.value}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
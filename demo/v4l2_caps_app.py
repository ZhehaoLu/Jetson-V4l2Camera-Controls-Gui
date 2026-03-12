#!/usr/bin/env python3
# apps/v4l2_caps_app.py
"""
CLI app that uses v4l2_caps.py utilities.

Copyright (c) 2026 Zhehao Lu
All rights reserved.

This source code may not be copied, modified, distributed, or used
without explicit written permission from the author.

Usage:
  python3 apps/v4l2_caps_app.py
  python3 apps/v4l2_caps_app.py --dev /dev/video0
"""

from __future__ import annotations

import argparse
import json
import os
import sys

# Allow running from repo root without installing as a package:
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core import v4l2_caps


def _capability_to_jsonable(c: v4l2_caps.Capability) -> dict:
    return {
        "fourcc": c.fourcc,
        "width": c.resolution.width,
        "height": c.resolution.height,
        "fps_num": c.framerate.num,
        "fps_den": c.framerate.den,
    }


def print_human(dev: str, caps: list[v4l2_caps.Capability]) -> None:
    if not caps:
        print(f"{dev}: no capabilities parsed")
        return

    print(f"== {dev} ==")
    for fourcc in v4l2_caps.available_formats(caps):
        print(f"  [{fourcc}]")
        for res in v4l2_caps.available_resolutions(caps, fourcc):
            frs = v4l2_caps.available_framerates(caps, fourcc, res)
            fr_str = ", ".join(fr.frac_str() for fr in frs)
            print(f"    {res.as_str()}: {fr_str}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", default="", help="Device node (e.g., /dev/video0). If omitted, list all /dev/videoN.")
    ap.add_argument("--json", action="store_true", help="Print capabilities in JSON.")
    args = ap.parse_args()

    devs = [args.dev] if args.dev else v4l2_caps.list_video_devices()
    if not devs:
        print("No /dev/video* devices found.")
        return 1

    all_out = {}
    for dev in devs:
        try:
            caps = v4l2_caps.get_capabilities(dev)
        except Exception as e:
            if args.json:
                all_out[dev] = {"error": str(e), "capabilities": []}
            else:
                print(f"{dev}: failed to query: {e}")
            continue

        if args.json:
            all_out[dev] = {
                "capabilities": [_capability_to_jsonable(c) for c in caps],
            }
        else:
            print_human(dev, caps)
            print()

    if args.json:
        print(json.dumps(all_out, indent=2, sort_keys=True))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
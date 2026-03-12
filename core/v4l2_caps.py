# v4l2_caps.py
"""
Pure V4L2 capability utilities.

Copyright (c) 2026 Zhehao Lu
All rights reserved.

This source code may not be copied, modified, distributed, or used
without explicit written permission from the author.

Provides:
  - list_video_devices()
  - get_capabilities(dev) -> list[Capability]
  - helper view functions for format -> resolution -> framerate selection
"""

from __future__ import annotations

import glob
import re
import subprocess
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, List, Optional, Tuple


# ----------------------------
# Data model
# ----------------------------
@dataclass(frozen=True)
class PixelFormat:
    fourcc: str
    description: Optional[str] = None  # e.g. "(UYVY 4:2:2)"


@dataclass(frozen=True)
class Resolution:
    width: int
    height: int

    def as_str(self) -> str:
        return f"{self.width}x{self.height}"


@dataclass(frozen=True)
class FrameRate:
    num: int
    den: int

    def fps(self) -> float:
        return self.num / self.den if self.den else 0.0

    def frac_str(self) -> str:
        return f"{self.num}/{self.den}"

    def pretty(self) -> str:
        return f"{self.fps():.3f} fps ({self.frac_str()})"


@dataclass(frozen=True)
class Capability:
    fourcc: str
    resolution: Resolution
    framerate: FrameRate


# ----------------------------
# Shell helpers
# ----------------------------
def sh(cmd: List[str]) -> str:
    return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)


def list_video_devices() -> List[str]:
    """
    Returns sorted /dev/videoN nodes.
    """
    devs = glob.glob("/dev/video*")
    devs = [d for d in devs if re.fullmatch(r"/dev/video\d+", d)]
    return sorted(devs, key=lambda p: int(re.findall(r"\d+", p)[0]))


def v4l2_list_formats_ext(dev: str) -> str:
    """
    Raw output from:
      v4l2-ctl -d /dev/videoX --list-formats-ext
    """
    return sh(["v4l2-ctl", "-d", dev, "--list-formats-ext"])


# ----------------------------
# Parsing
# ----------------------------

# fourcc: the 4-character pixel format code, e.g. "UYVY", "MJPG"
# desc:   the optional parenthesized description, e.g. "(UYVY 4:2:2)"
_FMT_RE = re.compile(r"\[\d+\]:\s+'(?P<fourcc>.{4})'\s*(?P<desc>\(.*\))?")

# Match a frame-size line such as:
# Size: Discrete 1920x1080 - w: width - h: height
_SIZE_RE = re.compile(r"Size:\s+Discrete\s+(?P<w>\d+)x(?P<h>\d+)")

# fps: the numeric fps value as text
_FPS_RE = re.compile(r"\((?P<fps>[\d.]+)\s+fps\)")


def _fps_float_to_fraction(fps: float) -> Fraction:
    """
    convert float fps into a rational
    limit_denominator avoids ugly fractions like 2997/100.0000002
    """
    if fps <= 0:
        return Fraction(0, 1)
    return Fraction(fps).limit_denominator(1000)


def parse_v4l2_formats_ext(text: str) -> Tuple[List[Capability], List[PixelFormat]]:
    """
    Parse v4l2-ctl --list-formats-ext into:
      - list of Capability (fourcc, resolution, framerate)
      - list of PixelFormat (fourcc + optional description)
    """
    capabilities: List[Capability] = []
    formats: dict[str, PixelFormat] = {}

    current_fourcc: Optional[str] = None
    current_desc: Optional[str] = None
    current_res: Optional[Resolution] = None

    for line in text.splitlines():
        m = _FMT_RE.search(line)
        if m:
            current_fourcc = m.group("fourcc")
            current_desc = (m.group("desc") or "").strip() or None
            if current_fourcc not in formats:
                formats[current_fourcc] = PixelFormat(
                    fourcc=current_fourcc,
                    description=current_desc,
                )
            current_res = None
            continue

        m = _SIZE_RE.search(line)
        if m and current_fourcc:
            current_res = Resolution(width=int(m.group("w")), height=int(m.group("h")))
            continue

        m = _FPS_RE.search(line)
        if m and current_fourcc and current_res:
            fps_f = float(m.group("fps"))
            frac = _fps_float_to_fraction(fps_f)
            fr = FrameRate(num=frac.numerator, den=frac.denominator)
            cap = Capability(fourcc=current_fourcc, resolution=current_res, framerate=fr)
            if cap not in capabilities:
                capabilities.append(cap)

    capabilities.sort(
        key=lambda c: (
            c.fourcc,
            -(c.resolution.width * c.resolution.height),
            -c.framerate.fps(),
            c.resolution.width,
            c.resolution.height,
        )
    )

    pf_list = sorted(formats.values(), key=lambda f: f.fourcc)
    return capabilities, pf_list


def get_capabilities(dev: str) -> List[Capability]:

    txt = v4l2_list_formats_ext(dev)
    caps, _ = parse_v4l2_formats_ext(txt)
    return caps


# -------
# Helper
# -------
def available_formats(caps: Iterable[Capability]) -> List[str]:
    return sorted({c.fourcc for c in caps})


def available_resolutions(caps: Iterable[Capability], fourcc: str) -> List[Resolution]:
    res = {c.resolution for c in caps if c.fourcc == fourcc}
    return sorted(res, key=lambda r: (-(r.width * r.height), r.width, r.height))


def available_framerates(caps: Iterable[Capability], fourcc: str, resolution: Resolution) -> List[FrameRate]:
    frs = {c.framerate for c in caps if c.fourcc == fourcc and c.resolution == resolution}
    return sorted(frs, key=lambda fr: -fr.fps())

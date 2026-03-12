# core/device.py

"""
Copyright (c) 2026 Zhehao Lu
All rights reserved.

This source code may not be copied, modified, distributed, or used
without explicit written permission from the author.
"""

from __future__ import annotations

from typing import List

from core import v4l2_ctrls, v4l2_caps


class V4L2Device:
    """
    High-level device abstraction.
    """

    def __init__(self, path: str):
        self.path = path

    # ----------------------------
    # Capabilities
    # ----------------------------

    def capabilities(self) -> List[v4l2_caps.Capability]:
        return v4l2_caps.get_capabilities(self.path)

    def formats(self) -> List[str]:
        caps = self.capabilities()
        return v4l2_caps.available_formats(caps)

    def resolutions(self, fourcc: str):
        caps = self.capabilities()
        return v4l2_caps.available_resolutions(caps, fourcc)

    def framerates(self, fourcc: str, resolution: v4l2_caps.Resolution):
        caps = self.capabilities()
        return v4l2_caps.available_framerates(caps, fourcc, resolution)

    # ----------------------------
    # Controls
    # ----------------------------

    def controls(self) -> List[v4l2_ctrls.Ctrl]:
        return v4l2_ctrls.get_ctrls(self.path)

    def set_control(self, name: str, value):
        v4l2_ctrls.set_ctrl(self.path, name, value)

    def get_control(self, name: str):
        return v4l2_ctrls.get_ctrl(self.path, name)

    # ----------------------------
    # Static helpers
    # ----------------------------

    @staticmethod
    def list_devices() -> List[str]:
        return v4l2_caps.list_video_devices()

    def __repr__(self) -> str:
        return f"V4L2Device({self.path})"
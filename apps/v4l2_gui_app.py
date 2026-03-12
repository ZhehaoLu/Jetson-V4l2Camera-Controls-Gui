#!/usr/bin/env python3
# apps/v4l2_gui_app.py

"""
Copyright (c) 2026 Zhehao Lu
All rights reserved.

This source code may not be copied, modified, distributed, or used
without explicit written permission from the author.
"""

import os
import sys

from PySide6 import QtWidgets

# Allow running without packaging
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core.device import V4L2Device
from core.v4l2_ctrls import is_control_type_supported
from gui.widgets import create_control_widget


class V4L2GuiApp(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("V4L2 Camera Inspector")
        self.resize(900, 700)

        self.setStyleSheet("""
        QToolBox::tab {
            font-weight: 600;
            padding: 6px;
        }
        """)

        self.device: V4L2Device | None = None

        # Top-level layout
        main_layout = QtWidgets.QVBoxLayout(self)

        # Device selector
        device_row = QtWidgets.QHBoxLayout()
        device_row.addWidget(QtWidgets.QLabel("Device:"))

        self.device_combo = QtWidgets.QComboBox()
        device_row.addWidget(self.device_combo)

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        device_row.addWidget(self.refresh_button)

        device_row.addStretch()
        main_layout.addLayout(device_row)

        # Scroll area
        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        main_layout.addWidget(self.scroll)

        self.content = QtWidgets.QWidget()
        self.scroll.setWidget(self.content)

        self.content_layout = QtWidgets.QVBoxLayout(self.content)

        # Signals
        self.refresh_button.clicked.connect(self.load_devices)
        self.device_combo.currentTextChanged.connect(self.on_device_changed)

        self.load_devices()

    # ----------------------------
    # Device Handling
    # ----------------------------

    def load_devices(self):
        self.device_combo.blockSignals(True)
        self.device_combo.clear()

        devs = V4L2Device.list_devices()
        self.device_combo.addItems(devs)

        self.device_combo.blockSignals(False)

        if devs:
            self.device_combo.setCurrentIndex(0)
            self.on_device_changed(devs[0])

    def on_device_changed(self, path: str):
        if not path:
            return

        self.device = V4L2Device(path)
        self.rebuild_ui()

    # ----------------------------
    # UI Build
    # ----------------------------

    def on_format_changed(self, fmt: str):
        self.res_combo.clear()
        self.fps_combo.clear()

        resolutions = self.device.resolutions(fmt)
        for res in resolutions:
            self.res_combo.addItem(res.as_str(), res)

        if self.res_combo.count():
            self.res_combo.setCurrentIndex(0)
            self.on_resolution_changed(None)

    def on_resolution_changed(self, _):
        self.fps_combo.clear()

        fmt = self.format_combo.currentText()
        res = self.res_combo.currentData()

        if not fmt or not res:
            return

        frs = self.device.framerates(fmt, res)
        for fr in frs:
            self.fps_combo.addItem(fr.frac_str(), fr)

        if self.fps_combo.count():
            self.fps_combo.setCurrentIndex(0)

    def update_pipeline(self):
        fmt = self.format_combo.currentText()
        res = self.res_combo.currentData()
        fr = self.fps_combo.currentData()

        if not fmt or not res or not fr:
            return

        pipe = (
            f"gst-launch-1.0 v4l2src device={self.device.path} ! "
            f"video/x-raw,format={fmt},width={res.width},height={res.height},framerate={fr.frac_str()} ! "
            f"autovideosink"
        )

        self.pipeline_edit.setText(pipe)

    def start_preview(self):
        import subprocess
        import shlex
        import os

        pipe = self.pipeline_edit.text()
        if not pipe:
            return

        args = shlex.split(pipe)

        self.proc = subprocess.Popen(
            args,
            preexec_fn=os.setsid  # start new process group
        )
        self.preview_button.setEnabled(False)
        self.stop_button.setEnabled(True)

    def stop_preview(self):
        import os
        import signal

        if self.proc and self.proc.poll() is None:
            os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)

        self.preview_button.setEnabled(True)
        self.stop_button.setEnabled(False)

    def rebuild_ui(self):
        # Clear content
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not self.device:
            return

        # -------- CAPABILITIES SECTION --------
        caps_label = QtWidgets.QLabel("Capabilities")
        caps_label.setStyleSheet("font-weight: bold; font-size: 16px;")
        self.content_layout.addWidget(caps_label)

        caps_box = QtWidgets.QGroupBox("Select Configuration")
        caps_layout = QtWidgets.QFormLayout(caps_box)
        self.content_layout.addWidget(caps_box)

        self.format_combo = QtWidgets.QComboBox()
        self.res_combo = QtWidgets.QComboBox()
        self.fps_combo = QtWidgets.QComboBox()

        caps_layout.addRow("Pixel Format", self.format_combo)
        caps_layout.addRow("Resolution", self.res_combo)
        caps_layout.addRow("Frame Rate", self.fps_combo)

        self.pipeline_edit = QtWidgets.QLineEdit()
        caps_layout.addRow("Pipeline", self.pipeline_edit)

        button_row = QtWidgets.QHBoxLayout()
        self.preview_button = QtWidgets.QPushButton("Preview")
        self.stop_button = QtWidgets.QPushButton("Stop")
        self.stop_button.setEnabled(False)
        button_row.addWidget(self.preview_button)
        button_row.addWidget(self.stop_button)
        caps_layout.addRow(button_row)

        # Populate formats
        for fmt in self.device.formats():
            self.format_combo.addItem(fmt)

        self.format_combo.currentTextChanged.connect(self.on_format_changed)
        self.res_combo.currentTextChanged.connect(self.on_resolution_changed)
        self.fps_combo.currentTextChanged.connect(self.update_pipeline)

        self.preview_button.clicked.connect(self.start_preview)
        self.stop_button.clicked.connect(self.stop_preview)

        if self.format_combo.count():
            self.format_combo.setCurrentIndex(0)
            self.on_format_changed(self.format_combo.currentText())

        # -------- CONTROLS SECTION --------
        controls_label = QtWidgets.QLabel("Controls")
        controls_label.setStyleSheet("font-weight: bold; font-size: 16px;")
        self.content_layout.addWidget(controls_label)

        try:
            ctrls = self.device.controls()
        except Exception as e:
            self.content_layout.addWidget(QtWidgets.QLabel(f"Failed to load controls: {e}"))
            return

        # Accordion-style expandable control groups
        toolbox = QtWidgets.QToolBox()
        self.content_layout.addWidget(toolbox)

        groups: dict[str, QtWidgets.QFormLayout] = {}

        for ctrl in ctrls:

            if not is_control_type_supported(ctrl):
                continue

            group_name = ctrl.definition.group.name

            if group_name not in groups:
                page = QtWidgets.QWidget()
                layout = QtWidgets.QFormLayout(page)
                layout.setFieldGrowthPolicy(QtWidgets.QFormLayout.AllNonFixedFieldsGrow)
                groups[group_name] = layout
                toolbox.addItem(page, group_name)

            widget = create_control_widget(ctrl, self.device)
            groups[group_name].addRow(ctrl.definition.name, widget)

        # Optional: start with first group expanded
        if toolbox.count() > 0:
            toolbox.setCurrentIndex(0)


# ----------------------------
# Main
# ----------------------------

def main():
    app = QtWidgets.QApplication(sys.argv)
    window = V4L2GuiApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
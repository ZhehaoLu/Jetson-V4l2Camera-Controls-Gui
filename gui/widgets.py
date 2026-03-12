# gui/widgets.py

"""
Copyright (c) 2026 Zhehao Lu
All rights reserved.

This source code may not be copied, modified, distributed, or used
without explicit written permission from the author.
"""

from __future__ import annotations

from PySide6 import QtWidgets, QtCore

from core.device import V4L2Device
from core.v4l2_ctrls import Ctrl


def create_control_widget(ctrl: Ctrl, device: V4L2Device) -> QtWidgets.QWidget:
    """
    Create a Qt widget for a given V4L2 control.

    Supports:
        - int
        - int64
        - bool
        - menu
        - intmenu
        - button

    Minimal logic, clean wiring.
    """

    definition = ctrl.definition
    state = ctrl.state

    # ---------------------------------
    # INT
    # ---------------------------------
    if definition.ctrl_type in ("int", "int64"):
        container = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        slider = QtWidgets.QSlider()
        slider.setOrientation(QtCore.Qt.Horizontal)

        spin = QtWidgets.QSpinBox()

        if definition.minimum is not None:
            slider.setMinimum(definition.minimum)
            spin.setMinimum(definition.minimum)

        if definition.maximum is not None:
            slider.setMaximum(definition.maximum)
            spin.setMaximum(definition.maximum)

        if definition.step is not None:
            spin.setSingleStep(definition.step)

        try:
            value = int(state.value) if state.value is not None else 0
        except ValueError:
            value = 0

        slider.setValue(value)
        spin.setValue(value)

        # Keep slider and spin in sync
        slider.valueChanged.connect(spin.setValue)
        spin.valueChanged.connect(slider.setValue)

        # On change -> set control
        def on_change(val: int):
            device.set_control(definition.name, val)

        slider.sliderReleased.connect(lambda: on_change(slider.value()))
        spin.editingFinished.connect(lambda: on_change(spin.value()))

        layout.addWidget(slider)
        layout.addWidget(spin)

        widget = container

    # ---------------------------------
    # BOOL
    # ---------------------------------
    elif definition.ctrl_type == "bool":
        checkbox = QtWidgets.QCheckBox()

        value = state.value == "1"
        checkbox.setChecked(value)

        def on_change(checked: bool):
            device.set_control(definition.name, int(checked))

        checkbox.stateChanged.connect(lambda _: on_change(checkbox.isChecked()))
        widget = checkbox

    # ---------------------------------
    # MENU
    # ---------------------------------
    elif definition.ctrl_type in ("menu", "intmenu"):
        combo = QtWidgets.QComboBox()

        if definition.menu:
            for idx, label in definition.menu:
                combo.addItem(label, idx)

        try:
            current_value = int(state.value)
        except (TypeError, ValueError):
            current_value = None

        if current_value is not None:
            index = combo.findData(current_value)
            if index >= 0:
                combo.setCurrentIndex(index)

        def on_change(index: int):
            value = combo.itemData(index)
            device.set_control(definition.name, value)

        combo.currentIndexChanged.connect(on_change)
        widget = combo

    # ---------------------------------
    # BUTTON
    # ---------------------------------
    elif definition.ctrl_type == "button":
        button = QtWidgets.QPushButton("Trigger")

        def on_click():
            device.set_control(definition.name, 1)

        button.clicked.connect(on_click)
        widget = button

    elif definition.ctrl_type == "str":
        line = QtWidgets.QLineEdit()

        # Show current value
        if state.value:
            line.setText(state.value)

        widget = line
    # ---------------------------------
    # Unsupported
    # ---------------------------------
    else:
        label = QtWidgets.QLabel(f"(unsupported type: {definition.ctrl_type})")
        widget = label

    # ---------------------------------
    # Respect flags
    # ---------------------------------
    if "read-only" in definition.flags or "inactive" in definition.flags:
        widget.setEnabled(False)

    return widget
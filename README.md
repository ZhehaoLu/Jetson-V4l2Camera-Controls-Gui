# Jetson V4L2 Camera Controls GUI

A lightweight PySide6-based GUI tool for inspecting and controlling V4L2 camera devices on Linux (especially Jetson).

This tool allows you to:

- Inspect **V4L2 capabilities** (pixel format / resolution / framerate)
- Inspect and modify **V4L2 controls**, grouped by control class
- Launch and stop a **GStreamer preview pipeline**
- Expand / collapse control groups via accordion-style UI

Designed to be simple, readable, and easy to extend.

---

# System Requirements

Tested on NVIDIA Jetson AGX Orin JetPack 6.2


# System Dependencies

Install required system packages:

```bash
sudo apt update
sudo apt install -y \
  v4l-utils \
  gstreamer1.0-tools \
  gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-good

# install pipenv if needed
python3 -m pip install --user pipenv

# install exactly what's in Pipfile.lock (preferred)
pipenv sync --dev

# or (less strict) install from Pipfile
pipenv install --dev
```

# Running Demos

```bash
## Camera control gui:
pipenv run python apps/v4l2_gui_app.py

## List camera capabilities:
pipenv run python demo/v4l2_caps_app.py --dev /dev/video0

## List camera controls:
pipenv run python demo/v4l2_ctrls_app.py --dev /dev/video0

## Full device inspection:
pipenv run python demo/v4l2_device_app.py --dev /dev/video0
```

<img width="2078" height="1064" alt="Screenshot from 2026-02-28 17-54-44" src="https://github.com/user-attachments/assets/f7e45f78-0698-4354-aead-4f46c82b5118" />

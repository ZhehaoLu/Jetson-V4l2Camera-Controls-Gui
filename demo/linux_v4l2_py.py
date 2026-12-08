from linuxpy.video.device import Device, BufferType

cam = Device.from_id(0)
cam.open()

print(cam.info.capabilities)

print(cam.info.formats)

print(cam.get_format(BufferType.VIDEO_CAPTURE))

for ctrl in cam.controls.values(): print(ctrl)
# Alioth panel geometry for OxygenOS

The active OxygenOS slot selects DTB 0 and DTBO 0. The active DTBO table
payload matches the Danda reference byte-for-byte. Its SHA-256 starts with
0aa5f3c07ba699e3. The active vendor_boot DTB bundle matches the Danda DTB
reference pinned by the Alioth workflow.

The running K11A 38 08 0A panel declares physical width 695 and height 1546.
Before this change the E404 type 1 path replaced them with 70 and 155.
OxygenOS reported approximately 3919 and 3933 physical DPI at 1080×2400.
The Alioth defconfig now selects the standard DSI parser for these two
properties. In the OxygenOS convention those tree values imply approximately
395 and 394 DPI. The active DTBO, panel timings, E404 ROM and DTBO type flags,
and the brightness fix are retained.

On the test build, compare the integrated display in adb shell dumpsys
display with the previous reading. Check the 60 Hz and 120 Hz modes and
brightness after suspend and wake. The expected DPI values are estimates
until verified with the OxygenOS display HAL on the device.

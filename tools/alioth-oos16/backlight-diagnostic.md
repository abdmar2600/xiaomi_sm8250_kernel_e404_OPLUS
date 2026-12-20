# Alioth backlight diagnostic build

The diagnostic branch enables CONFIG_ALIOTH_BACKLIGHT_DIAG for the Alioth
build. The option defaults to off in other builds. It keeps the last 512
display events in RAM, in sequence order, with timestamps in nanoseconds
since boot. Reading the trace does not clear it. Rebooting resets it.

Capture a normal baseline, a dark screen before touching the brightness
slider, and the recovered state after touching it. Capture the dark sample
before locking or rebooting if possible.

    adb shell cat /proc/alioth_backlight_diag > backlight-normal.txt
    adb shell cat /proc/alioth_backlight_diag > backlight-dark.txt
    adb shell cat /proc/alioth_backlight_diag > backlight-recovered.txt

Android SELinux policy controls whether the ADB shell can read the proc
entry. The kernel's read-only mode does not grant an SELinux permission.
Use an authorized diagnostic shell if the device already provides one.

The columns follow this table. A dash marks a reserved column.

| Event | a | b | c | d |
| --- | --- | --- | --- | --- |
| sde_request | framework brightness property | mapped panel level | backlight state | backlight power |
| sde_defer | old pending level | new pending level | — | — |
| sde_applied | mapped level | pending level before clearing | callback result | — |
| sde_scale | updates allowed | pending level | cached level | scale dirty |
| sde_scale_applied | applied level | brightness scale | SV scale | callback result |
| bridge_off | brightness property | updates allowed | pending level | panel operating mode switch pending |
| bridge_on | brightness property | pending level | DSI mode flags | panel update mode |
| display_unready | requested level | result | — | — |
| display_clock_on | requested level | scaled level before exposure mapping | clock result | — |
| display_panel, display_clock_off | requested level | level after exposure mapping | panel or clock result | — |
| panel_dcs | encoded level | configured DCS subtype | previous cached level | DCS result |
| panel_skip_dc | computed level | cached level | DC enabled | — |
| panel_skip_disabled | computed level | — | — | — |
| panel_skip_fod | computed level | cached level | — | — |
| panel_skip_hbm | computed level | fingerprint HBM enabled | HBM enabled | thermal HBM disabled |
| panel_thermal_cap | computed level | capped level | — | — |
| host_dcs, host_esd_skip | DCS 0x51 or 0x53 | first parameter | second parameter, or -1 | host result |

Compare both display_panel and display_clock_off because the existing caller
can return the clock cleanup result even when the panel operation failed.
The host rows also include brightness and control-display commands from
vendor command sets. A successful result reports a software transfer and
does not measure the panel's luminance. This build keeps the existing
brightness logic and error returns so the original fault can be reproduced.

## Wake regression and Firefly compatibility

The captured Xiaomi HAL stack showed both DisplayEffect::onResume and
HandleBrightnessInteract entering HandleBLFeatures and HandleBrightness.
The running HAL read 307 through the clone interface, looked up 153, and
wrote it to panel0-backlight/brightness after the composer restored 2046.
The three loaded displayfeature HAL binaries match the Danda vendor image.
The Firefly backlight class does not register brightness_clone. The
Alioth defconfig uses that layout while retaining the panel's normal
brightness attributes, the internal clone fields and thermal cooling.

On the fix build, check the device with an authorized diagnostic shell.

    adb shell 'su -c "ls /sys/class/backlight/panel0-backlight"'
    adb shell 'su -c "cat /proc/alioth_backlight_diag"'

The standard brightness node should be present and brightness_clone should
be absent. On the same ROM and brightness setting as the original failure,
repeat suspend and wake several times, both with and without fingerprint
unlock. Check that composer restores the expected panel level and that
displayfeature does not subsequently write 153. Check slider response,
auto-brightness, available dimming modes, and thermal cooling registration.
DC dimming and HBM behavior on hardware still require validation.

# Hardware support: ASUS Chromebook C201PA

## Known hardware

- Board family: Google Veyron Speedy
- SoC: Rockchip RK3288
- CPU: quad-core ARM Cortex-A17
- Architecture: 32-bit ARMv7 / Debian armhf
- Graphics: Mali-T764
- Internal radio: Broadcom BCM4354
- Firmware boot path: ChromeOS Depthcharge

## Linux support notes

The boot2deb `asus-c201/forky` recipe is the selected starting point. Its board notes report working USB boot, login, Wi-Fi, speakers, volume, display, keyboard, trackpad, eMMC, microSD and USB support on a C201 running libreboot. The published notes say original ChromeOS-firmware boot has not yet been confirmed on real hardware.

The project will therefore:
1. Keep the first release targeted at removable USB.
2. Test the original firmware path on the user's exact machine.
3. Record each peripheral test separately.
4. Avoid internal-storage installation until USB boot and recovery are proven.

## Current support status

| Component | Project status |
|---|---|
| ARMv7 Debian base | Planned through boot2deb |
| Depthcharge USB image | Build target; physical test required |
| Internal Wi-Fi | Expected from upstream recipe; verify on device |
| Display / keyboard / touchpad | Expected from upstream recipe; verify on device |
| Audio | Expected from upstream recipe; verify on device |
| Aither desktop | Installer scaffold added; not yet visually customized |
| Other Intel/AMD computers | Not supported by the first image |

See the [upstream C201 board notes](https://gregordinary.github.io/boot2deb/boards/asus-c201.html) for the detailed hardware matrix and firmware warnings.

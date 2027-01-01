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

## Diagnosing a USB boot that returns to ChromeOS

On the original ChromeOS firmware, first enable developer USB boot from a ChromeOS shell:

```sh
sudo crossystem dev_boot_usb=1 dev_boot_signed_only=0
```

Power the Chromebook fully off, insert the flashed image, power on, and select USB boot with Ctrl+U on the Chromebook's built-in keyboard. The firmware does not read the external USB keyboard at this screen.

The C201 board notes describe a short white display interval (about eight seconds from USB). A white screen lasting roughly a minute and then returning to the developer-mode screen is a failed boot, not a normal loading screen. Do not install the image to internal eMMC.

If the firmware returns to ChromeOS, keep the USB image unchanged. On a separate Linux computer, inspect the ext4 root partition for `BOOT2DEB-PANIC.txt` and its numbered backups. boot2deb writes this report when the kernel reaches its initramfs but cannot complete boot; it contains the kernel log and stalled-task information. If no report exists, the failure may be earlier in the kernel/initramfs or the USB device may not have been found or writable.

A successful CI image build is not proof of C201 hardware boot. The upstream C201 recipe has been tested on libreboot; original ChromeOS firmware is explicitly unverified. The project must record a successful physical USB boot on the stock firmware before calling this target supported.

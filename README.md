# Aither OS

Aither OS is a lightweight, Linux-based desktop operating system with an original Aither interface.

The first hardware target is the **ASUS Chromebook C201PA** (Rockchip RK3288 / ARMv7 / Debian armhf). The project will expand to other computers after the first device is working.

## Current status

This repository is at the foundation stage. The initial target is a bootable Debian-based image for the C201PA, followed by the Aither desktop and bundled applications. A successful build is not the same as a hardware-tested release; release notes will state exactly what has been tested.

## Hardware target: ASUS Chromebook C201PA

The C201PA uses the RK3288 SoC and ChromeOS Depthcharge firmware. A generic PC ISO will not boot on it. Aither OS uses the existing, board-specific `asus-c201/forky` recipe from [boot2deb](https://github.com/gregordinary/boot2deb), then layers Aither files on top.

The upstream board documentation currently marks this recipe as validated on a C201 running libreboot; original ChromeOS-firmware boot is not yet confirmed there. We will test USB boot before considering any internal-storage installation.

## Build

The image is built on a Linux x86_64 or arm64 host using Rust and boot2deb. See [docs/BUILDING.md](docs/BUILDING.md).

The first image is a minimal Debian base with an Aither desktop installer. Connect to Wi-Fi from the text console, then run:

```sh
sudo nmtui
sudo bash /usr/local/sbin/aither-install-desktop
```

The installer adds the XFCE desktop, LightDM, Thunar, terminal, browser, fonts and Aither branding. This staged approach keeps the initial ARM image build small while the desktop is developed.

## Safety

- Test from removable USB media first.
- Do not install to the Chromebook's internal eMMC during early testing.
- Enabling Chromebook Developer Mode erases local data. Back up anything important first.
- Writing an image to a USB drive erases that drive. Verify its device name before flashing.
- Never publish Wi-Fi passwords, private keys, or other secrets in this repository.

## Project layout

- `overlay/` — files copied into the target root filesystem.
- `scripts/` — build and maintenance helpers.
- `docs/` — hardware notes and build instructions.
- `.github/workflows/` — manually triggered image build.

## License

Project-specific source files are licensed under MIT unless a file says otherwise. The Linux kernel, Debian packages, boot2deb and other bundled components retain their own licenses.

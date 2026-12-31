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

The initial C201PA image is a staged Debian-based build. Once the desktop packages are installed, the first graphical login opens an Aither welcome screen with searchable country and time-zone dropdowns. After saving those choices, setup is skipped on future boots. The current desktop installation step still requires network access from the Debian console:

```sh
sudo nmtui
sudo bash /usr/local/sbin/aither-install-desktop
```

The desktop installer adds XFCE, LightDM, Thunar, Firefox ESR (shown in the app menu as **Aither Browser**), Aither Settings, fonts, and the Aither first-run setup. Aither Settings provides light and dark appearance choices; light is the intended default. The installer also creates a restricted local `guest` profile without administrator privileges. The guest profile is created but passwordless guest-session switching on the LightDM login screen is not yet wired up. The selected country and time zone are saved locally in /etc/aither/region.conf, and the system time zone is applied.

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

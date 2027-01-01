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

The C201PA image build installs the graphical desktop packages and Aither overlay into the image before it is flashed. On first boot, the Aither desktop first-boot hook configures LightDM and launches the Aither welcome flow; it should not require a separate desktop installation command. The build now runs boot2deb's QEMU first-boot/second-boot smoke test on the Debian base image before it packages the final Aither overlay image. This catches generic userland boot and first-boot failures, but it does not emulate the C201's Depthcharge firmware or verify the Chromebook's physical display and peripherals.

The Aither desktop includes LightDM, Thunar, **Aither Web** (a native GTK/WebKit browser with its own branded search-results page; Firefox is not used), Aither Home, Aither Settings, and desktop apps: Files, Browser, Notes, Photos, Paint, Screenshots, Clock, Calculator, Calendar, Text Editor, Terminal, and Aither AI. Aither Home provides a searchable app grid. Notes are stored locally in the user's Documents folder. Light mode is applied by default, and the Settings app can switch to a saved dark theme.

On the first boot, Aither automatically opens the welcome wizard through a temporary local bootstrap session; the owner does not need a starter password or a GitHub Actions password secret. The wizard asks for country/time zone and lets the owner optionally connect an Aither Account, then create the first local administrator account and choose its password. Only the region, account-creation, and reboot commands are temporarily permitted without a password for the bootstrap session. After the first administrator is created, the bootstrap Debian account is locked and its setup permissions are removed; automatic sign-in is disabled, and the next boot shows **Aither Login**, a dedicated GTK application built for Aither OS and registered as LightDM's greeter. It has its own full-screen purple interface, account chooser, manual username entry, password/PIN prompt, and direct launch into the Aither desktop session. It filters out system accounts and the temporary Debian bootstrap account. Aither Identity stores salted scrypt credential hashes in a root-only Aither-owned credential store; LightDM and the system PAM common-auth stack verify ordinary local-user credentials through Aither's PAM helper instead of /etc/shadow. Linux user records remain only for UID, groups, home directories, and session ownership. LightDM remains the display/session manager, not the credential authority. Additional accounts can be created from Aither Settings. Guest sign-in is disabled until its dedicated Aither flow is complete.

The Aither Account QR flow validates the signed-in Supabase user and returns the verified account identity to the setup wizard. It does not transmit a Linux password or store OAuth access/refresh tokens on the Chromebook. The current pairing API stores pending pair requests in process memory, so a Render restart expires active QR requests and this initial implementation is intended for a single API instance. The QR connection is currently used during first-run account setup; subsequent sign-ins use the local Aither Identity credential. The Aither credential database is independent of Linux shadow passwords; the initial local account can use a password or a 6–12 digit PIN.

### Updates in Aither Settings

Aither Settings checks only the official Aither OS GitHub Releases channel. A full C201PA system-image update requires backing up files and reflashing removable media; it is not an in-place Debian package operation. A release check can report that no stable Aither OS release has been published yet.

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

## Build without GitHub Actions or GitLab CI

You can build the C201PA image directly on your own Windows PC (using WSL2 Ubuntu) or Linux computer. No hosted pipeline or GitHub/GitLab account is required. Start with [docs/BUILDING.md](docs/BUILDING.md) and run `bash scripts/build-local.sh` (or `.\\scripts\\build-local.ps1` from PowerShell). The finished image and checksum are written to `dist/`.

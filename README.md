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

The desktop installer adds a lightweight Aither desktop session on Debian, with LightDM, Thunar, **Aither Web** (a native GTK/WebKit browser with its own branded search-results page; Firefox is not used), Aither Home, Aither Settings, and a collection of desktop apps: Files, Browser, Notes, Photos, Paint, Screenshots, Clock, Calculator, Calendar, Text Editor, Terminal, and Aither AI. Aither Home provides a searchable app grid. Notes are stored locally in the user's Documents folder. Light mode is applied by default, and the Settings app can switch to a saved dark theme.

The first-run wizard guides the user through country/time-zone selection, Aither Account connection using a provider-specific QR code, and creation of the first local Linux account with a PIN or password. QR approval uses the Aither Sign In service and requires the Render API and GitLab Pages deployments to be current. Startup is configured for automatic sign-in: the initial console session uses the built-in `debian` account, and after the first-run wizard creates the personal account, LightDM is configured to sign in to that account automatically. The local account credential is still required for administrator operations through `sudo`; it is not requested during normal startup. The installer also creates a restricted guest profile without administrator privileges; a guest-session choice is not yet enabled in the LightDM greeter. The selected country and time zone are saved locally in /etc/aither/region.conf, and the system time zone is applied.

Automatic sign-in is intended for a personally controlled device. Anyone with physical access can reach the automatically signed-in desktop, so do not rely on the startup login screen to protect personal files. The current build supports one personal account; a multi-account chooser will be added later.

The Aither Account QR flow validates the signed-in Supabase user and returns the verified account identity to the setup wizard. It does not transmit a Linux password or store OAuth access/refresh tokens on the Chromebook. The current pairing API stores pending pair requests in process memory, so a Render restart expires active QR requests and this initial implementation is intended for a single API instance. The QR connection is currently used during first-run account setup; subsequent LightDM sign-ins use the local PIN/password. A QR-enabled LightDM greeter for every later login is not yet implemented.

### Updates in Aither Settings

Aither Settings separates two update channels:

- **Aither OS updates** checks the official GitHub Releases page for a published system-image release and opens its release/download page. A full C201PA image update requires backing up files and reflashing removable media; it is not an in-place package operation.
- **Debian package updates** refreshes the configured Debian repositories and installs package/security updates on the current installation.

A release check can report that no stable release is published yet. This is different from Debian package updates, which can still be available independently.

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

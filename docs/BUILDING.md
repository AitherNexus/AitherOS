# Building Aither OS for the C201PA

## Build host

Use a Linux x86_64 or arm64 machine. The image is for the Chromebook's 32-bit ARMv7 processor (Debian armhf), not for Intel/AMD PCs.

The image foundation is the upstream `asus-c201/forky` recipe from [boot2deb](https://github.com/gregordinary/boot2deb). The C201 uses ChromeOS Depthcharge firmware and needs a board-specific signed-kernel image; do not substitute a generic Debian ARM image.

## Local build

Install Rust 1.95 or newer and a C toolchain, then:

```sh
git clone https://github.com/gregordinary/boot2deb.git
cd boot2deb
sudo apt install build-essential git qemu-user-static
cargo install --locked --path crates/cli
boot2deb doctor asus-c201/forky
boot2deb build asus-c201/forky
```

Follow any additional host-package instructions printed by `boot2deb doctor`.

From the AitherOS checkout, press the built image with the project overlay:

```sh
mkdir -p dist
boot2deb press asus-c201/forky "$PWD/dist/aither-os-c201.img" \
  --copy-tree "$PWD/overlay" --embed-image
xz -T0 -6 dist/aither-os-c201.img
```

Run the `press` command from the boot2deb checkout, and adjust the overlay path if your checkouts are in different directories.

## First boot

1. Flash the image to removable USB media with a disk-imaging tool.
2. Boot the Chromebook from USB using its built-in keyboard and the firmware's USB-boot flow.
3. Log in to the Debian console.
4. Connect to Wi-Fi with `sudo nmtui`.
5. Install the desktop with `sudo bash /usr/local/sbin/aither-install-desktop`.
6. Reboot with `sudo reboot`.
7. At the first XFCE login, use the Aither welcome screen to choose a country and time zone from searchable dropdowns. Press **Continue** to save the choices and enter the desktop. The welcome screen is not shown again for that user.

The desktop installer needs an internet connection to download Debian packages.

## GitHub Actions

The `Build Aither OS` workflow is manually triggered. It builds the upstream boot2deb tool, runs its host preflight, builds the C201 image, adds the Aither overlay, and uploads a compressed image artifact. A green workflow means the image was assembled; it does not prove that it boots on a physical C201PA.

## Important cautions

- Enabling ChromeOS Developer Mode performs a factory reset and erases local data.
- USB imaging erases the selected USB drive. Confirm the device carefully.
- Keep ChromeOS on internal storage while testing USB boot.
- Do not run `boot2deb-install-to` or write to `/dev/mmcblk0` during initial testing.
- The upstream recipe's validation history is hardware- and firmware-specific. Original ChromeOS-firmware boot still needs physical confirmation.

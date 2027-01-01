# Build Aither OS locally (no CI pipeline)

You can build the C201PA image on your own computer. This does not use GitHub Actions or GitLab CI, and does not require a GitHub/GitLab account. You do need an internet connection to download the source and Debian build dependencies.

## Windows 10/11

1. Install WSL2 and Ubuntu. Open **PowerShell as Administrator** and run:

   ```powershell
   wsl --install -d Ubuntu
   ```

2. Restart Windows if prompted, launch Ubuntu, and finish its first-time username/password setup.
3. In Ubuntu, install the build prerequisites:

   ```bash
   sudo apt update
   sudo apt install -y build-essential git qemu-user-static qemu-system-arm xz-utils curl ca-certificates pkg-config libssl-dev python3
   ```

4. Install Rust using the official installer:

   ```bash
   curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
   source "$HOME/.cargo/env"
   rustup update stable
   ```

5. Get the Aither OS source in WSL. Either clone it there, or use the Windows checkout through `/mnt/c`. For example:

   ```bash
   git clone https://github.com/AitherNexus/AitherOS.git
   cd AitherOS
   ```

6. Run the local builder:

   ```bash
   bash scripts/build-local.sh
   ```

   Alternatively, if your source is in a Windows folder, open PowerShell in that repository and run:

   ```powershell
   .\scripts\build-local.ps1
   ```

## Linux

Install the same Debian/Ubuntu packages and Rust stable, clone the repository, then run:

```bash
bash scripts/build-local.sh
```

## Output

The builder validates shell and Python files in the overlay, compiles boot2deb locally, runs its C201PA host check, builds the Debian ARM image, applies the Aither overlay, compresses the image, and writes a SHA-256 checksum.

- `dist/aither-os-c201.img.xz` — image to flash to USB.
- `dist/aither-os-c201.img.xz.sha256` — checksum file.
- `dist/build-info.txt` — build details.

The first build can take a long time and needs several gigabytes of free disk space. Keep the computer plugged in. The builder keeps downloaded build files in `.build/` so later builds can reuse them.

## Flashing

Install balenaEtcher on Windows or Linux, choose `dist/aither-os-c201.img.xz`, select the correct USB drive, and flash it. Flashing erases the selected USB drive. Do not drag the image file onto the USB in File Explorer.

## C201PA Wi-Fi support

Aither OS deliberately uses the upstream `asus-c201/forky` boot2deb recipe for the internal Broadcom BCM4354 SDIO radio. Keep this recipe and its RK3288 board/SoC firmware layer; do not substitute a `libre-forky` recipe, because linux-libre removes the firmware support required by the internal Wi-Fi device.

The local build script explicitly includes these networking packages in the image:

- `network-manager` — manages Wi-Fi connections.
- `wpasupplicant` — WPA/WPA2 authentication backend.
- `wireless-regdb` — wireless regulatory database.
- `rfkill` — radio block/unblock controls.
- `firmware-brcm80211` — Broadcom firmware package.

boot2deb also supplies the C201/Veyron-specific BCM4354 board NVRAM file from its RK3288 layer. That board-specific file is important; the generic firmware package alone is not the complete Wi-Fi configuration.

On the first boot, use Aither Settings' network controls when available, or use the boot2deb-supported fallback:

```bash
sudo nmtui
```

To inspect the radio and driver if Wi-Fi does not appear:

```bash
rfkill list
ip link
dmesg | grep -iE 'brcmfmac|brcm|firmware'
nmcli device status
```

This configuration is intended to preserve boot2deb's tested Linux Wi-Fi stack rather than reimplementing the hardware driver in Aither OS. Physical Wi-Fi operation still needs to be verified on the actual Chromebook after the image boots.

## Important limitations

- This creates an image for the ASUS Chromebook C201PA (RK3288 / ARMv7), not a normal Intel/AMD PC.
- A successful build does not prove the image boots on your Chromebook. USB boot and original ChromeOS-firmware compatibility still need physical testing.
- Do not install to the Chromebook's internal eMMC during initial testing.
- This local builder still downloads the upstream boot2deb source from GitHub. It does not use GitHub Actions, GitLab CI, or either service's pipeline runner.

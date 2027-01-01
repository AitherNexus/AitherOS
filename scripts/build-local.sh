#!/usr/bin/env bash
# Build Aither OS locally; no GitHub Actions or GitLab CI required.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${AITHER_BUILD_DIR:-$ROOT/.build}"
BOOT2DEB_DIR="$BUILD_DIR/boot2deb"
TOOL_ROOT="$BUILD_DIR/tools"
BIN_DIR="$TOOL_ROOT/bin"
DIST_DIR="$ROOT/dist"
RECIPE="asus-c201/forky"
IMAGE="$DIST_DIR/aither-os-c201.img"

log(){ printf '\n\033[1;35m[Aither OS]\033[0m %s\n' "$*"; }
fail(){ printf '\nERROR: %s\n' "$*" >&2; exit 1; }
trap 'rc=$?; printf "\nBuild stopped (exit %s). See the last error above.\n" "$rc" >&2' ERR

[[ "$(uname -s)" == Linux ]] || fail "Run this script inside Linux, WSL2 Ubuntu, or a Linux VM."
case "$(uname -m)" in x86_64|aarch64|arm64) ;; *) fail "Unsupported build host architecture: $(uname -m). Use x86_64 or ARM64 Linux.";; esac
command -v git >/dev/null || fail "Git is missing. Install it with: sudo apt-get install git"
command -v xz >/dev/null || fail "xz is missing. Install it with: sudo apt-get install xz-utils"
command -v cargo >/dev/null || fail "Rust/Cargo is missing. Install Rust with https://rustup.rs and reopen the terminal."
command -v python3 >/dev/null || fail "Python 3 is required for overlay validation."
command -v openssl >/dev/null || fail "OpenSSL is required to configure the initial account password."

log "Checking Aither OS source files"
[[ -d "$ROOT/overlay" ]] || fail "The overlay/ directory is missing. Run this from an AitherOS checkout."
mkdir -p "$BUILD_DIR" "$BIN_DIR" "$DIST_DIR"
while IFS= read -r -d '' file; do bash -n "$file"; done < <(find "$ROOT/overlay" -type f -name '*.sh' -print0)
python3 - <<'PY' "$ROOT/overlay"
import pathlib, sys
root = pathlib.Path(sys.argv[1])
files = list(root.rglob("*.py"))
settings = root / "usr/local/bin/aither-settings"
if settings.is_file():
    files.append(settings)
for path in files:
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
print(f"Validated {len(files)} Python source files.")
PY

log "Testing application double-click associations"
python3 "$ROOT/scripts/test-application-handler.py"
python3 "$ROOT/scripts/test-aither-identity.py"
python3 "$ROOT/scripts/test-aither-greeter.py"

log "Building bundled Aither applications as .aither packages"
python3 "$ROOT/scripts/build-builtin-aither-apps.py" --output-dir "$ROOT/overlay/usr/local/share/aither/packages"

if ! command -v qemu-system-arm >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1 && command -v sudo >/dev/null 2>&1; then
    log "Installing QEMU ARM system emulator for the required boot smoke test"
    sudo apt-get update
    sudo apt-get install -y qemu-system-arm
  else
    fail "QEMU ARM system emulator is missing. Install qemu-system-arm, then rerun the build."
  fi
fi

log "Preparing the upstream C201PA build tool"
if [[ ! -d "$BOOT2DEB_DIR/.git" ]]; then
  git clone --depth 1 https://github.com/gregordinary/boot2deb.git "$BOOT2DEB_DIR"
else
  git -C "$BOOT2DEB_DIR" pull --ff-only
fi

# Add quiet graphical boot arguments to the upstream depthcharge boot-method layer.
# Keep the stock 16 MiB C201 profile; never use the libreboot-only profile.
python3 - "$BOOT2DEB_DIR/boot-methods/depthcharge.toml" <<'PYBOOT'
import pathlib, re, sys
path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
match = re.search(r'(?m)^cmdline\s*=\s*"([^"]*)"\s*$', text)
if not match:
    raise SystemExit("Could not locate cmdline in boot-methods/depthcharge.toml.")
args = match.group(1).split()
for arg in ("quiet", "splash", "vt.global_cursor_default=0"):
    if arg not in args:
        args.append(arg)
updated = text[:match.start(1)] + " ".join(args) + text[match.end(1):]
path.write_text(updated, encoding="utf-8")
print("Configured quiet graphical boot in the depthcharge boot-method layer.")
PYBOOT

# Automatic local login uses this account password only for sudo/admin checks.
# The password itself is never written to the repository or build log; only its
# SHA-512-crypt hash is stored in the temporary boot2deb config and image shadow.
[[ -n "${AITHER_OS_PASSWORD:-}" ]] || fail "Set the AITHER_OS_PASSWORD environment variable (or GitHub Actions secret)."
[[ "${#AITHER_OS_PASSWORD}" -ge 12 ]] || fail "AITHER_OS_PASSWORD must be at least 12 characters."
password_hash="$(printf '%s' "$AITHER_OS_PASSWORD" | openssl passwd -6 -stdin)"
[[ "$password_hash" == '$6$'* ]] || fail "Could not create the initial account password hash."
export AITHER_PASSWORD_HASH="$password_hash"

# Keep the supplied first-boot password in a private temporary file for the
# upstream QEMU boot test. It is removed on every exit and is never logged.
TRY_PASSWORD_FILE="$BUILD_DIR/.aither-os-try-password"
(umask 077; printf '%s\n' "$AITHER_OS_PASSWORD" > "$TRY_PASSWORD_FILE")
trap 'rm -f "$TRY_PASSWORD_FILE"' EXIT
python3 - "$BOOT2DEB_DIR/base.toml" <<'PY'
import os, pathlib, re, sys
path = pathlib.Path(sys.argv[1])
config = path.read_text(encoding="utf-8")
hashed = os.environ["AITHER_PASSWORD_HASH"]
def replace_one(text, pattern, replacement, description):
    updated, count = re.subn(pattern, replacement, text, count=1, flags=re.M)
    if count != 1:
        raise SystemExit(f"Could not safely configure boot2deb setting: {description}")
    return updated
config = replace_one(config, r'^first_boot_password\s*=\s*"[^"]*"\s*$', 'first_boot_password = "supplied"', "first_boot_password")
config = replace_one(config, r'^first_boot_password_expire\s*=\s*(?:true|false)\s*$', 'first_boot_password_expire = false', "first_boot_password_expire")
config = re.sub(r'^first_boot_password_hash\s*=.*\n?', '', config, flags=re.M)
anchor = 'first_boot_password = "supplied"'
config = config.replace(anchor, anchor + '\nfirst_boot_password_hash = "' + hashed + '"', 1)
path.write_text(config.rstrip() + '\n', encoding="utf-8")
PY
unset AITHER_OS_PASSWORD AITHER_PASSWORD_HASH password_hash
log "Configured the initial account password securely; LightDM will require it at sign-in."

log "Increasing the C201 image capacity for the expanded desktop"
python3 - "$BOOT2DEB_DIR/base.toml" <<'PY'
import pathlib, re, sys
path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
updated, count = re.subn(r'(?m)^image_size\s*=\s*"[^"]+"\s*$', 'image_size     = "3G"', text, count=1)
if count != 1:
    raise SystemExit("Could not safely set the boot2deb base image_size to 3G.")
path.write_text(updated, encoding="utf-8")
print("Configured a 3 GiB disk image to leave room for the Aither desktop and system packages.")
PY

log "Adding the independent Aither desktop and custom Aither Web browser to the image package set"
python3 - "$BOOT2DEB_DIR/base.toml" <<'PY'
import pathlib, re, sys
path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
packages = [
    "xserver-xorg", "xserver-xorg-video-fbdev",
    "xserver-xorg-input-libinput",
    "openbox", "lightdm", "lxpolkit",
    "thunar", "thunar-archive-plugin", "file-roller", "xterm", "htop", "arandr", "x11-xserver-utils", "xinput",
    "galculator", "orage", "ristretto", "xfce4-screenshooter", "mousepad",
    "abiword", "gnumeric", "claws-mail",
    "atril", "mpv", "blueman", "xarchiver", "network-manager-gnome", "xfce4-power-manager", "xfce4-settings", "brightnessctl", "plymouth", "plymouth-themes",
    "network-manager", "wpasupplicant", "wireless-regdb", "rfkill", "firmware-brcm80211", "dbus-x11", "sudo", "adb",
    "python3-gi", "gir1.2-gtk-3.0", "gir1.2-webkit2-4.1", "fonts-inter", "fonts-noto-core", "fonts-font-awesome",
    "papirus-icon-theme", "adwaita-icon-theme", "desktop-base",
    "polkitd", "pkexec", "python3-tk", "python3-qrcode",
    "python3-pil", "iso-codes", "tzdata",
    "alsa-utils", "brightnessctl", "xdotool", "rofi", "xbindkeys", "wmctrl",
]
match = re.search(r"(?m)^packages\s*=\s*\[", text)
if not match:
    raise SystemExit("Could not find the boot2deb base packages list.")
end = text.find("\n]", match.end())
if end < 0:
    raise SystemExit("Could not find the end of the boot2deb base packages list.")
block = text[match.end():end]
existing = set(re.findall(r'"([^"]+)"', block))
additions = [name for name in packages if name not in existing]
if additions:
    rendered = "".join(f'    "{name}",\n' for name in additions)
    text = text[:end] + "\n" + rendered.rstrip("\n") + text[end:]
path.write_text(text, encoding="utf-8")
print(f"Added {len(additions)} graphical desktop packages to boot2deb.")
PY

test -x "$ROOT/overlay/etc/boot2deb/first-boot.d/30-aither-desktop" || fail "The Aither desktop first-boot hook is missing or not executable."
sh -n "$ROOT/overlay/etc/boot2deb/first-boot.d/30-aither-desktop"
test -f "$ROOT/overlay/etc/lightdm/lightdm.conf.d/50-aither-autologin.conf" || fail "LightDM automatic-login configuration is missing."
test -f "$ROOT/overlay/usr/share/xsessions/aither.desktop" || fail "The Aither desktop session entry is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-session" || fail "The Aither desktop session launcher is missing."
test -f "$ROOT/overlay/etc/xdg/autostart/aither-keyboard.desktop" || fail "Aither keyboard autostart entry is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-keyboard-setup" || fail "Aither keyboard shortcut setup is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-open-file" || fail "Aither package handler is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-web" || fail "The custom Aither Web browser is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-paint" || fail "Aither Paint is missing."
test -f "$ROOT/overlay/usr/local/lib/lightdm/guest-account" || fail "The temporary guest account helper is missing."
test -f "$ROOT/overlay/usr/share/aither-web/start.html" || fail "The custom Aither Web start page is missing."
test -f "$ROOT/overlay/usr/share/icons/hicolor/scalable/apps/aither-web.svg" || fail "The Aither Web icon is missing."
test -f "$ROOT/overlay/usr/share/applications/aither-package-handler.desktop" || fail "Aither package handler desktop entry is missing."
test -f "$ROOT/overlay/usr/share/mime/packages/aither-apps.xml" || fail "Aither package MIME definitions are missing."
test -f "$ROOT/overlay/etc/xdg/mimeapps.list" || fail "Aither package MIME associations are missing."
python3 - "$ROOT/overlay" <<'PY'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for name in ("aither-home", "aither-settings", "aither-open-file", "aither-web", "aither-notes", "aither-power-menu", "aither-paint", "aither-task-manager", "aither-hardware-keys"):
    path = root / "usr/local/bin" / name
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
print("Validated the Aither desktop shell, Paint, Settings, file handler, Web browser, and Notes.")
PY
bash -n "$ROOT/overlay/usr/local/bin/aither-session"
test -f "$ROOT/overlay/etc/systemd/logind.conf.d/50-aither-power-key.conf" || fail "Aither power-key configuration is missing."
sh -n "$ROOT/overlay/usr/local/bin/aither-keyboard-setup"

log "Increasing ext4 inode capacity for the desktop root filesystem"
python3 "$ROOT/scripts/patch-boot2deb-inode-density.py" "$BOOT2DEB_DIR/crates/engine/src/image/ext4.rs"

log "Compiling boot2deb (first run can take several minutes)"
cargo install --locked --path "$BOOT2DEB_DIR/crates/cli" --root "$TOOL_ROOT" --force
export PATH="$BIN_DIR:$PATH"
command -v boot2deb >/dev/null || fail "boot2deb did not install correctly."

log "Resolving the expanded desktop package set and refreshing the recipe lock"
boot2deb --root "$BOOT2DEB_DIR" update "$RECIPE"
log "Running build-host preflight"
boot2deb --root "$BOOT2DEB_DIR" doctor "$RECIPE"
log "Building the Debian ARMv7 base image"
CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}" boot2deb --root "$BOOT2DEB_DIR" build "$RECIPE"
log "Booting the freshly built C201 base image twice under QEMU"
boot2deb --root "$BOOT2DEB_DIR" try "$RECIPE" --password-file "$TRY_PASSWORD_FILE" --timeout 1800
rm -f "$TRY_PASSWORD_FILE"
trap - EXIT
log "QEMU first-boot and second-boot checks passed"
log "Applying the Aither OS overlay and assembling the disk image"
rm -f "$IMAGE" "$IMAGE.xz" "$IMAGE.xz.sha256" "$DIST_DIR/build-info.txt"
boot2deb --root "$BOOT2DEB_DIR" press "$RECIPE" "$IMAGE" --copy-tree "$ROOT/overlay" --embed-image
[[ -s "$IMAGE" ]] || fail "boot2deb completed without creating the expected image: $IMAGE"
log "Compressing the image"
xz -T0 -6 "$IMAGE"
(
  cd "$DIST_DIR"
  sha256sum "$(basename "$IMAGE").xz" > "$(basename "$IMAGE").xz.sha256"
)
{
  printf 'Product: Aither OS\n'
  printf 'Target: ASUS Chromebook C201PA (RK3288 / ARMv7 / Debian armhf)\n'
  printf 'Recipe: %s\n' "$RECIPE"
  printf 'Built: %s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
  printf 'Host: %s %s\n' "$(uname -s)" "$(uname -m)"
  printf 'Source: %s\n' "$ROOT"
  printf 'Image: %s\n' "$(basename "$IMAGE").xz"
} > "$DIST_DIR/build-info.txt"
log "Build complete"
printf '\nImage:   %s\nChecksum: %s\nDetails:  %s\n' "$IMAGE.xz" "$IMAGE.xz.sha256" "$DIST_DIR/build-info.txt"
printf 'Flash the .img.xz file with balenaEtcher. Do not copy it onto the USB as a normal file.\n'
, text)
if not match:
    raise SystemExit("Could not locate cmdline in boot-methods/depthcharge.toml.")
args = match.group(1).split()
for arg in ("quiet", "splash", "vt.global_cursor_default=0"):
    if arg not in args:
        args.append(arg)
updated = text[:match.start(1)] + " ".join(args) + text[match.end(1):]
path.write_text(updated, encoding="utf-8")
print("Configured quiet graphical boot in the depthcharge boot-method layer.")
PYBOOT

# Automatic local login uses this account password only for sudo/admin checks.
# The password itself is never written to the repository or build log; only its
# SHA-512-crypt hash is stored in the temporary boot2deb config and image shadow.
[[ -n "${AITHER_OS_PASSWORD:-}" ]] || fail "Set the AITHER_OS_PASSWORD environment variable (or GitHub Actions secret)."
[[ "${#AITHER_OS_PASSWORD}" -ge 12 ]] || fail "AITHER_OS_PASSWORD must be at least 12 characters."
password_hash="$(printf '%s' "$AITHER_OS_PASSWORD" | openssl passwd -6 -stdin)"
[[ "$password_hash" == '$6$'* ]] || fail "Could not create the initial account password hash."
export AITHER_PASSWORD_HASH="$password_hash"

# Keep the supplied first-boot password in a private temporary file for the
# upstream QEMU boot test. It is removed on every exit and is never logged.
TRY_PASSWORD_FILE="$BUILD_DIR/.aither-os-try-password"
(umask 077; printf '%s\n' "$AITHER_OS_PASSWORD" > "$TRY_PASSWORD_FILE")
trap 'rm -f "$TRY_PASSWORD_FILE"' EXIT
python3 - "$BOOT2DEB_DIR/base.toml" <<'PY'
import os, pathlib, re, sys
path = pathlib.Path(sys.argv[1])
config = path.read_text(encoding="utf-8")
hashed = os.environ["AITHER_PASSWORD_HASH"]
def replace_one(text, pattern, replacement, description):
    updated, count = re.subn(pattern, replacement, text, count=1, flags=re.M)
    if count != 1:
        raise SystemExit(f"Could not safely configure boot2deb setting: {description}")
    return updated
config = replace_one(config, r'^first_boot_password\s*=\s*"[^"]*"\s*$', 'first_boot_password = "supplied"', "first_boot_password")
config = replace_one(config, r'^first_boot_password_expire\s*=\s*(?:true|false)\s*$', 'first_boot_password_expire = false', "first_boot_password_expire")
config = re.sub(r'^first_boot_password_hash\s*=.*\n?', '', config, flags=re.M)
anchor = 'first_boot_password = "supplied"'
config = config.replace(anchor, anchor + '\nfirst_boot_password_hash = "' + hashed + '"', 1)
path.write_text(config.rstrip() + '\n', encoding="utf-8")
PY
unset AITHER_OS_PASSWORD AITHER_PASSWORD_HASH password_hash
log "Configured the initial account password securely; LightDM will require it at sign-in."

log "Increasing the C201 image capacity for the expanded desktop"
python3 - "$BOOT2DEB_DIR/base.toml" <<'PY'
import pathlib, re, sys
path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
updated, count = re.subn(r'(?m)^image_size\s*=\s*"[^"]+"\s*$', 'image_size     = "3G"', text, count=1)
if count != 1:
    raise SystemExit("Could not safely set the boot2deb base image_size to 3G.")
path.write_text(updated, encoding="utf-8")
print("Configured a 3 GiB disk image to leave room for the Aither desktop and system packages.")
PY

log "Adding the independent Aither desktop and custom Aither Web browser to the image package set"
python3 - "$BOOT2DEB_DIR/base.toml" <<'PY'
import pathlib, re, sys
path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
packages = [
    "xserver-xorg", "xserver-xorg-video-fbdev",
    "xserver-xorg-input-libinput",
    "openbox", "lightdm", "lxpolkit",
    "thunar", "thunar-archive-plugin", "file-roller", "xterm", "htop", "arandr", "x11-xserver-utils", "xinput",
    "galculator", "orage", "ristretto", "xfce4-screenshooter", "mousepad",
    "abiword", "gnumeric", "claws-mail",
    "atril", "mpv", "blueman", "xarchiver", "network-manager-gnome", "xfce4-power-manager", "xfce4-settings", "brightnessctl", "plymouth", "plymouth-themes",
    "network-manager", "wpasupplicant", "wireless-regdb", "rfkill", "firmware-brcm80211", "dbus-x11", "sudo", "adb",
    "python3-gi", "gir1.2-gtk-3.0", "gir1.2-webkit2-4.1", "fonts-inter", "fonts-noto-core", "fonts-font-awesome",
    "papirus-icon-theme", "adwaita-icon-theme", "desktop-base",
    "polkitd", "pkexec", "python3-tk", "python3-qrcode",
    "python3-pil", "iso-codes", "tzdata",
    "alsa-utils", "brightnessctl", "xdotool", "rofi", "xbindkeys", "wmctrl",
]
match = re.search(r"(?m)^packages\s*=\s*\[", text)
if not match:
    raise SystemExit("Could not find the boot2deb base packages list.")
end = text.find("\n]", match.end())
if end < 0:
    raise SystemExit("Could not find the end of the boot2deb base packages list.")
block = text[match.end():end]
existing = set(re.findall(r'"([^"]+)"', block))
additions = [name for name in packages if name not in existing]
if additions:
    rendered = "".join(f'    "{name}",\n' for name in additions)
    text = text[:end] + "\n" + rendered.rstrip("\n") + text[end:]
path.write_text(text, encoding="utf-8")
print(f"Added {len(additions)} graphical desktop packages to boot2deb.")
PY

test -x "$ROOT/overlay/etc/boot2deb/first-boot.d/30-aither-desktop" || fail "The Aither desktop first-boot hook is missing or not executable."
sh -n "$ROOT/overlay/etc/boot2deb/first-boot.d/30-aither-desktop"
test -f "$ROOT/overlay/etc/lightdm/lightdm.conf.d/50-aither-autologin.conf" || fail "LightDM automatic-login configuration is missing."
test -f "$ROOT/overlay/usr/share/xsessions/aither.desktop" || fail "The Aither desktop session entry is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-session" || fail "The Aither desktop session launcher is missing."
test -f "$ROOT/overlay/etc/xdg/autostart/aither-keyboard.desktop" || fail "Aither keyboard autostart entry is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-keyboard-setup" || fail "Aither keyboard shortcut setup is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-open-file" || fail "Aither package handler is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-web" || fail "The custom Aither Web browser is missing."
test -f "$ROOT/overlay/usr/local/bin/aither-paint" || fail "Aither Paint is missing."
test -f "$ROOT/overlay/usr/local/lib/lightdm/guest-account" || fail "The temporary guest account helper is missing."
test -f "$ROOT/overlay/usr/share/aither-web/start.html" || fail "The custom Aither Web start page is missing."
test -f "$ROOT/overlay/usr/share/icons/hicolor/scalable/apps/aither-web.svg" || fail "The Aither Web icon is missing."
test -f "$ROOT/overlay/usr/share/applications/aither-package-handler.desktop" || fail "Aither package handler desktop entry is missing."
test -f "$ROOT/overlay/usr/share/mime/packages/aither-apps.xml" || fail "Aither package MIME definitions are missing."
test -f "$ROOT/overlay/etc/xdg/mimeapps.list" || fail "Aither package MIME associations are missing."
python3 - "$ROOT/overlay" <<'PY'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
for name in ("aither-home", "aither-settings", "aither-open-file", "aither-web", "aither-notes", "aither-power-menu", "aither-paint", "aither-task-manager", "aither-hardware-keys"):
    path = root / "usr/local/bin" / name
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
print("Validated the Aither desktop shell, Paint, Settings, file handler, Web browser, and Notes.")
PY
bash -n "$ROOT/overlay/usr/local/bin/aither-session"
test -f "$ROOT/overlay/etc/systemd/logind.conf.d/50-aither-power-key.conf" || fail "Aither power-key configuration is missing."
sh -n "$ROOT/overlay/usr/local/bin/aither-keyboard-setup"

log "Increasing ext4 inode capacity for the desktop root filesystem"
python3 "$ROOT/scripts/patch-boot2deb-inode-density.py" "$BOOT2DEB_DIR/crates/engine/src/image/ext4.rs"

log "Compiling boot2deb (first run can take several minutes)"
cargo install --locked --path "$BOOT2DEB_DIR/crates/cli" --root "$TOOL_ROOT" --force
export PATH="$BIN_DIR:$PATH"
command -v boot2deb >/dev/null || fail "boot2deb did not install correctly."

log "Resolving the expanded desktop package set and refreshing the recipe lock"
boot2deb --root "$BOOT2DEB_DIR" update "$RECIPE"
log "Running build-host preflight"
boot2deb --root "$BOOT2DEB_DIR" doctor "$RECIPE"
log "Building the Debian ARMv7 base image"
CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}" boot2deb --root "$BOOT2DEB_DIR" build "$RECIPE"
log "Booting the freshly built C201 base image twice under QEMU"
boot2deb --root "$BOOT2DEB_DIR" try "$RECIPE" --password-file "$TRY_PASSWORD_FILE" --timeout 1800
rm -f "$TRY_PASSWORD_FILE"
trap - EXIT
log "QEMU first-boot and second-boot checks passed"
log "Applying the Aither OS overlay and assembling the disk image"
rm -f "$IMAGE" "$IMAGE.xz" "$IMAGE.xz.sha256" "$DIST_DIR/build-info.txt"
boot2deb --root "$BOOT2DEB_DIR" press "$RECIPE" "$IMAGE" --copy-tree "$ROOT/overlay" --embed-image
[[ -s "$IMAGE" ]] || fail "boot2deb completed without creating the expected image: $IMAGE"
log "Compressing the image"
xz -T0 -6 "$IMAGE"
(
  cd "$DIST_DIR"
  sha256sum "$(basename "$IMAGE").xz" > "$(basename "$IMAGE").xz.sha256"
)
{
  printf 'Product: Aither OS\n'
  printf 'Target: ASUS Chromebook C201PA (RK3288 / ARMv7 / Debian armhf)\n'
  printf 'Recipe: %s\n' "$RECIPE"
  printf 'Built: %s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
  printf 'Host: %s %s\n' "$(uname -s)" "$(uname -m)"
  printf 'Source: %s\n' "$ROOT"
  printf 'Image: %s\n' "$(basename "$IMAGE").xz"
} > "$DIST_DIR/build-info.txt"
log "Build complete"
printf '\nImage:   %s\nChecksum: %s\nDetails:  %s\n' "$IMAGE.xz" "$IMAGE.xz.sha256" "$DIST_DIR/build-info.txt"
printf 'Flash the .img.xz file with balenaEtcher. Do not copy it onto the USB as a normal file.\n'

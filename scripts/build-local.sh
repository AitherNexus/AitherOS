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
command -v bash >/dev/null || fail "Bash is required."

log "Checking Aither OS source files"
[[ -d "$ROOT/overlay" ]] || fail "The overlay/ directory is missing. Run this from an AitherOS checkout."
mkdir -p "$BUILD_DIR" "$BIN_DIR" "$DIST_DIR"
while IFS= read -r -d '' file; do bash -n "$file"; done < <(find "$ROOT/overlay" -type f -name '*.sh' -print0)
python3 - <<'PY' "$ROOT/overlay"
import pathlib, sys
root = pathlib.Path(sys.argv[1])
files = list(root.rglob("*.py"))
for path in files:
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
print(f"Validated {len(files)} Python source files.")
PY
log "Preparing the upstream C201PA build tool"
if [[ ! -d "$BOOT2DEB_DIR/.git" ]]; then
  git clone --depth 1 https://github.com/gregordinary/boot2deb.git "$BOOT2DEB_DIR"
else
  git -C "$BOOT2DEB_DIR" pull --ff-only
fi
# Configure a supplied first-boot password from the builder's private GitHub Secret.
# Only the SHA-512-crypt hash is written into the temporary boot2deb checkout.
if [[ -n "${AITHER_OS_PASSWORD:-}" ]]; then
  [[ "${#AITHER_OS_PASSWORD}" -ge 12 ]] || fail "AITHER_OS_PASSWORD must be at least 12 characters."
  command -v openssl >/dev/null || fail "OpenSSL is required to hash AITHER_OS_PASSWORD."
  password_hash="$(printf '%s' "$AITHER_OS_PASSWORD" | openssl passwd -6 -stdin)"
  [[ "$password_hash" == '$6
cargo install --locked --path "$BOOT2DEB_DIR/crates/cli" --root "$TOOL_ROOT" --force
export PATH="$BIN_DIR:$PATH"
command -v boot2deb >/dev/null || fail "boot2deb did not install correctly."

log "Running build-host preflight"
boot2deb --root "$BOOT2DEB_DIR" doctor "$RECIPE"
log "Building the Debian ARMv7 base image"
CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}" boot2deb --root "$BOOT2DEB_DIR" build "$RECIPE"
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
* ]] || fail "Could not create the first-boot password hash."
  python3 - "$BOOT2DEB_DIR/base.toml" "$password_hash" <<'PY'
import pathlib, re, sys
path = pathlib.Path(sys.argv[1])
hashed = sys.argv[2]
config = path.read_text(encoding="utf-8")
updated, count = re.subn(
    r'(?m)^first_boot_password\s*=\s*"generated"\s*
cargo install --locked --path "$BOOT2DEB_DIR/crates/cli" --root "$TOOL_ROOT" --force
export PATH="$BIN_DIR:$PATH"
command -v boot2deb >/dev/null || fail "boot2deb did not install correctly."

log "Running build-host preflight"
boot2deb --root "$BOOT2DEB_DIR" doctor "$RECIPE"
log "Building the Debian ARMv7 base image"
CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}" boot2deb --root "$BOOT2DEB_DIR" build "$RECIPE"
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
,
    'first_boot_password = "supplied"',
    config,
    count=1,
)
if count != 1:
    raise SystemExit("Could not safely locate boot2deb's first_boot_password setting.")
if re.search(r'(?m)^first_boot_password_hash\s*=', updated):
    raise SystemExit("A first_boot_password_hash setting already exists; refusing to duplicate it.")
path.write_text(updated.rstrip() + '\n\nfirst_boot_password_hash = "' + hashed + '"\n', encoding="utf-8")
PY
  unset AITHER_OS_PASSWORD password_hash
  log "Configured the supplied first-boot password (hash only)."
fi

log "Compiling boot2deb (first run can take several minutes)"
cargo install --locked --path "$BOOT2DEB_DIR/crates/cli" --root "$TOOL_ROOT" --force
export PATH="$BIN_DIR:$PATH"
command -v boot2deb >/dev/null || fail "boot2deb did not install correctly."

log "Running build-host preflight"
boot2deb --root "$BOOT2DEB_DIR" doctor "$RECIPE"
log "Building the Debian ARMv7 base image"
CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}" boot2deb --root "$BOOT2DEB_DIR" build "$RECIPE"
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

#!/usr/bin/env python3
"""Headless source checks for the native Aither LightDM greeter."""
from pathlib import Path
import ast

root = Path(__file__).resolve().parents[1]
greeter = root / "overlay/usr/local/bin/aither-greeter"
source = greeter.read_text(encoding="utf-8")
ast.parse(source, filename=str(greeter))
required = [
    'gi.require_version("LightDM", "1")',
    "LightDM.Greeter()",
    "LightDM.UserList.get_instance()",
    "self.greeter.connect_to_daemon_sync()",
    'self.greeter.authenticate(username)',
    "self.greeter.respond(response)",
    'greeter.start_session_sync("aither")',
    'name in ("debian", "nobody", "nobody4", "noaccess")',
    "user.get_uid() < 1000",
    'self.window.fullscreen()',
    "Welcome back",
    "Use another account",
]
for item in required:
    if item not in source:
        raise AssertionError(f"Aither Login is missing required behavior: {item}")

default_config = (root / "overlay/etc/lightdm/lightdm.conf.d/50-aither-autologin.conf").read_text(encoding="utf-8")
if "greeter-session=aither-greeter" not in default_config:
    raise AssertionError("Default LightDM configuration does not use Aither Login")

desktop = (root / "overlay/usr/share/xgreeters/aither-greeter.desktop").read_text(encoding="utf-8")
if "Name=Aither Login" not in desktop or "Exec=/usr/local/bin/aither-greeter" not in desktop:
    raise AssertionError("Aither greeter desktop entry is invalid")

installer = (root / "overlay/usr/local/sbin/aither-install-desktop").read_text(encoding="utf-8")
if "gir1.2-lightdm-1" not in installer:
    raise AssertionError("Installer does not install the LightDM Python API")
if "lightdm-gtk-greeter" in installer:
    raise AssertionError("Installer must not install the Debian GTK greeter")

# Verify the first-run wizard cannot be dismissed and presents a proper welcome page.
first_run = root / "overlay/usr/local/share/aither/first-run.py"
first_run_source = first_run.read_text(encoding="utf-8")
ast.parse(first_run_source, filename=str(first_run))
for item in (
    'root.attributes("-fullscreen",True)',
    'root.protocol("WM_DELETE_WINDOW",prevent_close)',
    'def welcome_page():',
    'text="Get started"',
    'welcome_page();root.mainloop()',
):
    if item not in first_run_source:
        raise AssertionError(f"First-run setup is missing required behavior: {item}")

# Verify the graphical PolicyKit agent is started before the first-run wizard.
session = (root / "overlay/usr/local/bin/aither-session").read_text(encoding="utf-8")
if "lxpolkit" not in session or "FIRST_RUN_MARKER" not in session or "while [[ ! -f" not in session:
    raise AssertionError("Aither session must start a graphical auth agent and require setup completion")

# Verify the taskbar is not destroyed/recreated on every clock tick.
home = (root / "overlay/usr/local/bin/aither-home").read_text(encoding="utf-8")
ast.parse(home, filename="aither-home")
if 'signature = (tuple(windows[:6]), tuple(sorted(colors.items())))' not in home:
    raise AssertionError("Aither Home taskbar does not cache its widget state")
if "clock_button.configure" not in home:
    raise AssertionError("Aither Home taskbar clock is not updated without rebuilding controls")
if "visible = APPS" not in home or "draw_app_icon(c," not in home:
    raise AssertionError("Every Aither desktop app must be shown with an illustrated icon")
if 'draw_app_icon(icon, 19, 19, 32, name, colors)' not in home:
    raise AssertionError("The full Start menu must show illustrated icons for every app")
for shortcut in ('<Control-Escape>', '<Control-Alt-q>'):
    if shortcut not in home:
        raise AssertionError(f"Aither desktop shortcut is missing: {shortcut}")

# Verify Wi-Fi is managed by the graphical Control Center, not a terminal emulator.
home_source = (root / "overlay/usr/local/bin/aither-home").read_text(encoding="utf-8")
for item in (
    'def open_network_settings(self):',
    'def refresh_wifi_networks(self):',
    'def connect_wifi(self):',
    'def toggle_wifi(self):',
    'self._nmcli(args, timeout=35)',
    'text="Control center"',
):
    if item not in home_source:
        raise AssertionError(f"Graphical Wi-Fi Control Center is missing: {item}")
if 'subprocess.Popen(["xterm", "-e", "nmtui"])' in home_source:
    raise AssertionError("Wi-Fi must not launch a terminal-based network UI")
if '("PDF Reader", "PDF", ["atril"])' not in home_source or '("Media Player", "PLAY", ["mpv"])' not in home_source:
    raise AssertionError("The expanded built-in app catalogue is incomplete")
if "tk.Scrollbar" in home_source or "yscrollcommand" in home_source:
    raise AssertionError("Aither desktop must not require visible scrollbars")
if "columns = min(5" not in home_source or "tile_w =" not in home_source or "for index, app in enumerate(visible)" not in home_source:
    raise AssertionError("Aither app launcher must render its responsive no-scrollbar app grid")

setup_source = (root / "overlay/usr/local/share/aither/first-run.py").read_text(encoding="utf-8")
if 'label(account,"Username")' not in setup_source or 'label(account,"Password")' not in setup_source or 'label(account,"Confirm password")' not in setup_source:
    raise AssertionError("First-run setup must request username and password")
if 'method":"password"' not in setup_source or "Local sign-in method" in setup_source or "PIN (6–12 digits)" in setup_source:
    raise AssertionError("First-run setup must create a password-based local sign-in")

if "Optional: connect Aither Account with QR" not in setup_source:
    raise AssertionError("Aither Account linking must be clearly marked optional")
if 'if not identity["user"]' in setup_source:
    raise AssertionError("Aither Account linking must not block local account creation")
if "tk.Scrollbar" in setup_source or "yscrollcommand" in setup_source:
    raise AssertionError("First-run setup must not use visible scrollbars")
if '"username":user' not in setup_source or '"credential":secret' not in setup_source:
    raise AssertionError("First-run setup must pass the chosen username and password to local account creation")
if '"network-manager-applet"' not in (root / "scripts/build-local.sh").read_text(encoding="utf-8"):
    raise AssertionError("Graphical NetworkManager tools are not included in the image")

build_script = (root / "scripts/build-local.sh").read_text(encoding="utf-8")

# The owner chooses the first administrator password in setup; CI must never
# require or inject a starter password. The bootstrap account receives only
# narrowly scoped setup permissions and is locked after account creation.
first_boot = (root / "overlay/etc/boot2deb/first-boot.d/30-aither-desktop").read_text(encoding="utf-8")
account_creator = (root / "overlay/usr/local/sbin/aither-create-account").read_text(encoding="utf-8")
workflow = (root / ".github/workflows/build.yml").read_text(encoding="utf-8")
if "AITHER_OS_PASSWORD" in build_script or "AITHER_OS_PASSWORD" in workflow:
    raise AssertionError("The image build must not require a starter-password secret")
if "TRY_PASSWORD_FILE" in build_script or "openssl passwd" in build_script:
    raise AssertionError("The image builder must not create a user-supplied bootstrap password")
if 'boot2deb --root "$BOOT2DEB_DIR" try "$RECIPE" --timeout 1800' not in build_script:
    raise AssertionError("QEMU must use boot2deb's per-image generated test credential")
if "first_boot_password_expire = false" not in build_script:
    raise AssertionError("The hidden bootstrap account must not expire before the setup wizard can provision the administrator")
if '["sudo","-n","/usr/local/sbin/aither-apply-region",code,selected]' not in first_run_source:
    raise AssertionError("Region setup must use the restricted bootstrap permission")
if '["sudo","-n","/usr/local/sbin/aither-create-account"]' not in first_run_source:
    raise AssertionError("First administrator creation must use the restricted bootstrap permission")
if '["sudo","-n","/usr/bin/systemctl","reboot"]' not in first_run_source:
    raise AssertionError("Setup completion must be able to reboot without a starter password")
if "NOPASSWD: /usr/local/sbin/aither-apply-region *, /usr/local/sbin/aither-create-account, /usr/bin/systemctl reboot" not in first_boot:
    raise AssertionError("Bootstrap sudo access must be restricted to setup and reboot actions")
if '"--groups", "sudo,audio,video"' not in account_creator:
    raise AssertionError("The first account must be created as the administrator")
if "bootstrap_policy.write_text" not in account_creator or '["usermod", "--lock", "debian"]' not in account_creator:
    raise AssertionError("Creating the first administrator must lock the bootstrap account and retire its setup permissions")
if "AITHER_OS_PASSWORD" in workflow:
    raise AssertionError("GitHub Actions must not request a starter-password secret")

# Parse every embedded Python heredoc in the build script. Shell syntax checks alone
# do not catch Python syntax errors inside these blocks.
lines = build_script.splitlines()
for index, line in enumerate(lines):
    match = __import__("re").search(r"<<'([A-Za-z0-9_]+)'", line)
    if not match:
        continue
    delimiter = match.group(1)
    body = []
    for candidate in lines[index + 1:]:
        if candidate == delimiter:
            break
        body.append(candidate)
    else:
        raise AssertionError(f"Unterminated Python heredoc: {delimiter}")
    ast.parse("\n".join(body), filename=f"build-local.sh:{delimiter}")

if 'boot-methods/depthcharge.toml' not in build_script or 'vt.global_cursor_default=0' not in build_script:
    raise AssertionError("The stock C201 depthcharge boot method is missing the graphical splash command line patch")
if "asus-c201-libreboot" in build_script:
    raise AssertionError("The build must remain compatible with the original Chromebook firmware")
if '"plymouth"' not in build_script or '"plymouth-themes"' not in build_script:
    raise AssertionError("Graphical boot splash packages are missing")
if 'plymouth-set-default-theme spinner' not in (root / "overlay/etc/boot2deb/first-boot.d/30-aither-desktop").read_text(encoding="utf-8"):
    raise AssertionError("Aither graphical boot splash is not configured")

print("PASS: native Aither Login, mandatory first-run welcome, graphical authentication agent, and stable taskbar")

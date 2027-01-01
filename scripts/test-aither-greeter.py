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
if "self.clock_button.configure" not in home:
    raise AssertionError("Aither Home taskbar clock is not updated without rebuilding controls")

print("PASS: native Aither Login, mandatory first-run welcome, graphical authentication agent, and stable taskbar")

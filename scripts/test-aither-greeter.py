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

print("PASS: native Aither Login syntax, LightDM authentication, account selection, and session launch")

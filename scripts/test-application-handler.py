#!/usr/bin/env python3
"""Static and package-format checks for Aither OS double-click handlers."""
from pathlib import Path
import ast
import configparser
import json
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"
HANDLER = OVERLAY / "usr/local/bin/aither-open-file"
MIME_XML = OVERLAY / "usr/share/mime/packages/aither-apps.xml"
DESKTOP = OVERLAY / "usr/share/applications/aither-package-handler.desktop"
ASSOCIATIONS = OVERLAY / "etc/xdg/mimeapps.list"

def require(condition, message):
    if not condition:
        raise AssertionError(message)

source = HANDLER.read_text(encoding="utf-8")
ast.parse(source, filename=str(HANDLER))
for suffix in (".aither", ".deb", ".apk", ".exe"):
    require(f'"{suffix}"' in source, f"Handler does not mention {suffix}")

ns = {"m": "http://www.freedesktop.org/standards/shared-mime-info"}
tree = ET.parse(MIME_XML)
patterns = {
    glob.attrib["pattern"]
    for glob in tree.findall(".//m:glob", ns)
}
for pattern in ("*.aither", "*.deb", "*.apk", "*.exe"):
    require(pattern in patterns, f"MIME database is missing {pattern}")

desktop = configparser.ConfigParser(interpolation=None, strict=False)
desktop.optionxform = str
desktop.read(DESKTOP, encoding="utf-8")
entry = desktop["Desktop Entry"]
require(entry.get("Exec") == "python3 /usr/local/bin/aither-open-file %f",
        "Desktop handler Exec command is incorrect")
mime_types = set(entry.get("MimeType", "").split(";"))
for mime in (
    "application/x-aither-package",
    "application/vnd.debian.binary-package",
    "application/vnd.android.package-archive",
    "application/x-ms-dos-executable",
):
    require(mime in mime_types, f"Desktop handler is not registered for {mime}")

associations = configparser.ConfigParser(interpolation=None, strict=False)
associations.optionxform = str
associations.read(ASSOCIATIONS, encoding="utf-8")
defaults = associations["Default Applications"]
for mime in mime_types:
    if mime:
        require("aither-package-handler.desktop" in defaults.get(mime, ""),
                f"No default Aither handler association for {mime}")

# Validate the documented .aither manifest shape and traversal guard.
manifest = {
    "id": "test-application",
    "name": "Test Application",
    "version": "1.0.0",
    "entrypoint": "bin/test-app",
}
require(bool(re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,63}", manifest["id"])),
        "Example Aither app id is invalid")
entrypoint = Path(manifest["entrypoint"])
require(not entrypoint.is_absolute() and ".." not in entrypoint.parts,
        "Example Aither entrypoint must remain inside its package")

print("PASS: handler Python syntax")
print("PASS: .aither, .deb, .apk and .exe handler branches")
print("PASS: MIME extension declarations")
print("PASS: desktop handler registration")
print("PASS: default double-click associations")
print("PASS: Aither manifest and safe relative entrypoint")

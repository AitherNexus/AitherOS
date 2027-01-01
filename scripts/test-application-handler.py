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

# Image files must open in Photos without an application chooser.
photos_path = OVERLAY / "usr/share/applications/aither-photos.desktop"
photos = configparser.ConfigParser(interpolation=None, strict=False)
photos.optionxform = str
photos.read(photos_path, encoding="utf-8")
photos_entry = photos["Desktop Entry"]
require(photos_entry.get("Exec") == "ristretto %F",
        "Aither Photos must accept image paths from the file manager")
image_types = ("image/png", "image/jpeg", "image/gif", "image/bmp", "image/tiff", "image/webp")
for mime in image_types:
    require(defaults.get(mime) == "aither-photos.desktop;",
            f"{mime} must open directly in Aither Photos")
    require(mime in photos_entry.get("MimeType", "").split(";"),
            f"Aither Photos is not registered for {mime}")
require('suffix in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".webp")' in source,
        "The Aither file handler must route common image files to Photos")
print("PASS: PNG and common image formats open directly in Aither Photos")
print("PASS: Aither manifest and safe relative entrypoint")

# Exercise the actual .aither installer without opening GUI windows or launching
# untrusted test code. Tkinter is stubbed so this test also runs on headless CI.
import importlib.util
import os
import sys
import tempfile
import types
import zipfile
from unittest.mock import patch

fake_tk = types.ModuleType("tkinter")
fake_messagebox = types.ModuleType("tkinter.messagebox")
fake_messagebox.askyesno = lambda *args, **kwargs: True
fake_messagebox.showerror = lambda *args, **kwargs: None
fake_messagebox.showinfo = lambda *args, **kwargs: None
fake_simpledialog = types.ModuleType("tkinter.simpledialog")
fake_simpledialog.askstring = lambda *args, **kwargs: None
fake_tk.messagebox = fake_messagebox
fake_tk.simpledialog = fake_simpledialog

with patch.dict(sys.modules, {
    "tkinter": fake_tk,
    "tkinter.messagebox": fake_messagebox,
    "tkinter.simpledialog": fake_simpledialog,
}):
    loader = importlib.machinery.SourceFileLoader("aither_open_file_test", str(HANDLER))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    require(spec is not None and spec.loader is not None, "Could not load the application handler")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    with tempfile.TemporaryDirectory(prefix="aither-handler-test-") as temp:
        home = Path(temp)
        package = home / "sample.aither"
        with zipfile.ZipFile(package, "w") as archive:
            archive.writestr("manifest.json", json.dumps({
                "id": "sample-app",
                "name": "Sample App",
                "version": "1.0.0",
                "entrypoint": "bin/start",
            }))
            archive.writestr("bin/start", "#!/bin/sh\\necho test\\n")

        with patch.dict(os.environ, {"HOME": str(home)}):
            with patch.object(module.subprocess, "Popen") as launch:
                module.install_aither_package(package, None)
                installed = home / ".local/opt/sample-app/bin/start"
                require(installed.is_file(), "Aither package entrypoint was not installed")
                require(bool(installed.stat().st_mode & 0o111), "Installed entrypoint is not executable")
                require(launch.call_count == 1, "Installed Aither app was not launched")

            unsafe = home / "unsafe.aither"
            with zipfile.ZipFile(unsafe, "w") as archive:
                archive.writestr("manifest.json", json.dumps({
                    "id": "unsafe-app",
                    "name": "Unsafe App",
                    "entrypoint": "../outside",
                }))
            with patch.object(module.messagebox, "showerror") as showerror:
                module.install_aither_package(unsafe, None)
                require(showerror.call_count == 1, "Unsafe entrypoint was not rejected")

print("PASS: valid .aither package installs and launches")
print("PASS: unsafe .aither entrypoint is rejected")

# Verify the built-in Aither AI application is actually packaged as .aither.
AI_SOURCE = ROOT / "apps/aither-ai"
AI_MANIFEST = json.loads((AI_SOURCE / "manifest.json").read_text(encoding="utf-8"))
require(AI_MANIFEST.get("id") == "aither-ai", "Built-in Aither AI package id is incorrect")
require(AI_MANIFEST.get("entrypoint") == "bin/aither-ai", "Built-in Aither AI entrypoint is incorrect")
AI_ENTRY = AI_SOURCE / AI_MANIFEST["entrypoint"]
ast.parse(AI_ENTRY.read_text(encoding="utf-8"), filename=str(AI_ENTRY))
AI_LAUNCHER = OVERLAY / "usr/local/bin/aither-ai"
launcher_source = AI_LAUNCHER.read_text(encoding="utf-8")
ast.parse(launcher_source, filename="aither-ai-launcher")
require("/usr/local/share/aither/packages/aither-ai.aither" in launcher_source,
        "Aither AI launcher does not install the bundled .aither package")
HOME_SOURCE = (OVERLAY / "usr/local/bin/aither-home").read_text(encoding="utf-8")
ast.parse(HOME_SOURCE, filename="aither-home")
require('("Aither AI", "AI", ["/usr/local/bin/aither-ai"])' in HOME_SOURCE,
        "Aither AI is missing from Aither Home")

# Check that every app exposed by Aither Home has a real launcher and runtime.
home_tree = ast.parse(HOME_SOURCE, filename="aither-home")
app_assignment = next(
    node for node in home_tree.body
    if isinstance(node, ast.Assign)
    and any(isinstance(target, ast.Name) and target.id == "APPS" for target in node.targets)
)
app_catalogue = ast.literal_eval(app_assignment.value)
app_names = {item[0] for item in app_catalogue}
expected_apps = {
    "Aither AI", "Aither Web", "Settings", "Notes", "Files", "Terminal",
    "Paint", "Clock", "Calculator", "Calendar", "Photos", "Screenshots",
    "Text Editor", "PDF Reader", "Media Player", "Task Manager", "Documents", "Spreadsheets", "Mail",
    "Power Manager", "Bluetooth Manager", "Archive Manager",
}
require(app_names == expected_apps,
        f"Aither Home app catalogue differs from the supported app set: {sorted(app_names ^ expected_apps)}")
package_for_command = {
    "libreoffice": "libreoffice-writer", "gnumeric": "gnumeric", "claws-mail": "claws-mail",
    "thunar": "thunar", "xterm": "xterm", "galculator": "galculator",
    "orage": "orage", "ristretto": "ristretto",
    "xfce4-screenshooter": "xfce4-screenshooter", "mousepad": "mousepad",
    "atril": "atril", "mpv": "mpv", "xfce4-taskmanager": "xfce4-taskmanager",
    "xfce4-power-manager-settings": "xfce4-power-manager",
    "blueman-manager": "blueman", "xarchiver": "xarchiver",
}
build_source = (ROOT / "scripts/build-local.sh").read_text(encoding="utf-8")
for app_name, _short, command in app_catalogue:
    executable = command[0]
    if executable == "/usr/bin/python3" and len(command) > 1:
        launcher_path = OVERLAY / command[1].lstrip("/")
        require(launcher_path.is_file(), f"{app_name} Python launcher is missing: {command[1]}")
    elif executable.startswith("/"):
        launcher_path = OVERLAY / executable.lstrip("/")
        require(launcher_path.is_file(), f"{app_name} launcher is missing: {executable}")
    else:
        package_name = package_for_command.get(executable)
        require(package_name is not None, f"{app_name} has no declared runtime package for {executable}")
        require(f'"{package_name}"' in build_source,
                f"{app_name} runtime package {package_name} is missing from the image")
# Files must use the branded launcher and retain Thunar's full file operations.
files_launcher = OVERLAY / "usr/local/bin/aither-files"
require(files_launcher.is_file(), "Aither Files launcher is missing")
ast.parse(files_launcher.read_text(encoding="utf-8"), filename="aither-files")
files_entry = configparser.ConfigParser(interpolation=None, strict=False)
files_entry.optionxform = str
files_entry.read(OVERLAY / "usr/share/applications/aither-files.desktop", encoding="utf-8")
require(files_entry["Desktop Entry"].get("Name") == "Files",
        "File manager application title must be Files")
require(files_entry["Desktop Entry"].get("Exec") == "/usr/bin/python3 /usr/local/bin/aither-files %U",
        "Files desktop entry must use the Aither Files launcher")
require('["thunar", target]' in files_launcher.read_text(encoding="utf-8"),
        "Aither Files must launch the full Thunar file manager")
print("PASS: Files has its own title, launcher, and full file-manager backend")

# Aither Web includes core browser features.
browser_source = (OVERLAY / "usr/local/bin/aither-web").read_text(encoding="utf-8")
ast.parse(browser_source, filename="aither-web")
for feature in ("WebKit2.WebContext.get_default()", "download-started", "add_bookmark",
                "show_history", "show_downloads", "on_key_press", "Gtk.Notebook",
                "decide-policy", "on_decide_policy", "handle_aither_address"):
    require(feature in browser_source, f"Aither Web is missing browser feature: {feature}")
print("PASS: Aither Web has tabs, bookmarks, history, downloads and keyboard shortcuts")

# The Task Manager is a first-party Aither app, not a generic XFCE launcher.
task_source = OVERLAY / "usr/local/bin/aither-task-manager"
require(task_source.is_file(), "Aither Task Manager implementation is missing")
ast.parse(task_source.read_text(encoding="utf-8"), filename="aither-task-manager")
task_desktop = configparser.ConfigParser(interpolation=None, strict=False)
task_desktop.optionxform = str
task_desktop.read(OVERLAY / "usr/share/applications/aither-task-manager.desktop", encoding="utf-8")
require(task_desktop["Desktop Entry"].get("Exec") == "/usr/bin/python3 /usr/local/bin/aither-task-manager",
        "Aither Task Manager desktop entry does not launch the native app")
require('("Task Manager", "TASK", ["/usr/bin/python3", "/usr/local/bin/aither-task-manager"])' in HOME_SOURCE,
        "Aither Home does not use the official Aither Task Manager")
print("PASS: native Aither Task Manager implementation, launcher, and desktop registration")
ui_theme = OVERLAY / "usr/local/lib/aither/ui_theme.py"
require(ui_theme.is_file(), "Shared native Aither app theme helper is missing")
ast.parse(ui_theme.read_text(encoding="utf-8"), filename="ui_theme.py")
for themed_app in ("aither-settings", "aither-notes", "aither-paint", "aither-clock", "aither-task-manager"):
    app_source = (OVERLAY / "usr/local/bin" / themed_app).read_text(encoding="utf-8")
    require("apply_tk_theme(root)" in app_source,
            f"{themed_app} does not apply the shared live light/dark theme")
print("PASS: all built-in Tk apps follow Aither light and dark mode live")

# Verify Chromebook hardware keys use the adaptive ALSA/backlight helper.
hardware = OVERLAY / "usr/local/bin/aither-hardware-keys"
hardware_source = hardware.read_text(encoding="utf-8")
ast.parse(hardware_source, filename="aither-hardware-keys")
keyboard_source = (OVERLAY / "usr/local/bin/aither-keyboard-setup").read_text(encoding="utf-8")
for binding in ("XF86AudioMute", "XF86AudioLowerVolume", "XF86AudioRaiseVolume",
                "XF86MonBrightnessDown", "XF86MonBrightnessUp"):
    require(binding in keyboard_source, f"Chromebook hardware key binding is missing: {binding}")
require("/usr/bin/python3 /usr/local/bin/aither-hardware-keys volume-up" in keyboard_source
        and "/usr/bin/python3 /usr/local/bin/aither-hardware-keys volume-down" in keyboard_source
        and "/usr/bin/python3 /usr/local/bin/aither-hardware-keys mute" in keyboard_source,
        "Volume keys do not use the adaptive Aither audio handler")
require('for card in range(0, 5)' in hardware_source and '("Master", "Speaker", "Headphone", "PCM", "DAC", "Playback")' in hardware_source,
        "Audio helper does not discover the available ALSA mixer control")
print("PASS: Chromebook volume and brightness keys use adaptive hardware controls")

session_source = (OVERLAY / "usr/local/bin/aither-session").read_text(encoding="utf-8")
require("aither-voice" not in session_source and "VOICE_PID" not in session_source,
        "Aither Voice must not be started by the desktop session")
theme_source = (OVERLAY / "usr/local/bin/aither-apply-theme").read_text(encoding="utf-8")
require('"gtk-theme"' in theme_source and '"icon-theme"' in theme_source,
        "Aither theme changes must update GTK application and icon defaults")
require("xfsettingsd" in session_source,
        "The XSettings daemon must broadcast appearance changes to running GTK apps")
print("PASS: no Aither Voice startup and consistent GTK/icon appearance switching")

paint_entry = configparser.ConfigParser(interpolation=None, strict=False)
paint_entry.optionxform = str
paint_entry.read(OVERLAY / "usr/share/applications/aither-paint.desktop", encoding="utf-8")
require(paint_entry["Desktop Entry"].get("Exec") == "/usr/local/bin/aither-paint",
        "Paint desktop shortcut does not launch the actual Aither Paint app")
print(f"PASS: all {len(app_catalogue)} Aither Home apps have a valid launcher and included runtime")

builder_path = ROOT / "scripts/build-builtin-aither-apps.py"
builder_spec = importlib.util.spec_from_file_location("aither_builtin_builder", builder_path)
require(builder_spec is not None and builder_spec.loader is not None,
        "Could not load the built-in app package builder")
builder = importlib.util.module_from_spec(builder_spec)
builder_spec.loader.exec_module(builder)
with tempfile.TemporaryDirectory(prefix="aither-builtins-test-") as temp:
    built_package = builder.build_package(AI_SOURCE, Path(temp))
    require(built_package.name == "aither-ai.aither", "Built-in package filename is incorrect")
    require(zipfile.is_zipfile(built_package), "Built-in Aither AI package is not a ZIP archive")
    with zipfile.ZipFile(built_package) as archive:
        packed_manifest = json.loads(archive.read("manifest.json"))
        require(packed_manifest["id"] == "aither-ai", "Built-in package manifest is incorrect")
        require("bin/aither-ai" in archive.namelist(), "Built-in package is missing its entrypoint")
print("PASS: Aither AI is built into a .aither package and launched through its installer")
print("PASS: Aither Home includes the bundled Aither AI launcher")

# Verify Aither Web is a native browser with its own in-browser search UI.
BROWSER = OVERLAY / "usr/local/bin/aither-web"
browser_source = BROWSER.read_text(encoding="utf-8")
ast.parse(browser_source, filename=str(BROWSER))
require("WebKit2.WebView.new_with_context(self.context)" in browser_source and "view.get_user_content_manager()" in browser_source, "Aither Web is not using its shared persistent WebKit browser profile")
require("html.duckduckgo.com/html/" in browser_source, "Aither Web custom search provider is missing")
require("def results_document(" in browser_source, "Aither Web does not render its own search-results page")
require('register_script_message_handler("aitherSearch")' in browser_source and "aitherSearch.postMessage" in browser_source,
        "Aither Web does not route its internal search action into its browser")
require("Firefox" not in browser_source, "Aither Web must not launch Firefox")
require("if len(sys.argv) > 1:" in browser_source and "browser.current_view().load_uri(target)" in browser_source,
        "Aither Web does not handle URLs opened by other desktop applications")
start_page = (OVERLAY / "usr/share/aither-web/start.html").read_text(encoding="utf-8")
require("aitherSearch.postMessage(v)" in start_page, "Aither Web start-page search does not use its native search bridge")
require("Search the web or enter an address" in start_page, "Aither Web start page is missing its search field")
print("PASS: Aither Web uses its own WebKit window and renders custom web-search results")


# Exercise Aither Search parsing without importing GTK/WebKit (headless CI safe).
import html as html_module
import urllib.parse as urllib_parse
from html.parser import HTMLParser

browser_tree = ast.parse(browser_source, filename=str(BROWSER))
parser_nodes = [
    node for node in browser_tree.body
    if isinstance(node, ast.ClassDef) and node.name == "SearchParser"
]
document_nodes = [
    node for node in browser_tree.body
    if isinstance(node, ast.FunctionDef) and node.name == "results_document"
]
require(len(parser_nodes) == 1 and len(document_nodes) == 1,
        "Aither Search parser or result renderer is missing")
isolated = ast.Module(body=parser_nodes + document_nodes, type_ignores=[])
namespace = {
    "HTMLParser": HTMLParser,
    "urllib": types.SimpleNamespace(parse=urllib_parse),
    "html": html_module,
    "MAX_RESULTS": 15,
}
exec(compile(isolated, str(BROWSER), "exec"), namespace)
parser = namespace["SearchParser"]()
parser.feed(
    '<div class="result"><a class="result__a" href="https://example.com/a">'
    'Example &amp; Site</a><a class="result__snippet">Useful snippet &amp; detail</a></div>'
    '<a class="result__a" href="javascript:alert(1)">Unsafe result</a>'
)
parser.close()
require(len(parser.results) == 1, "Aither Search did not filter invalid result URLs")
require(parser.results[0]["title"] == "Example & Site", "Aither Search did not decode result titles")
require(parser.results[0]["snippet"] == "Useful snippet & detail", "Aither Search did not capture snippets")
rendered = namespace["results_document"]('<script>alert("x")</script>', parser.results)
require("&lt;script&gt;" in rendered, "Search query text is not HTML-escaped")
require("Useful snippet &amp; detail" in rendered, "Search snippets are not safely rendered")
require("javascript:" not in rendered, "Unsafe search result URL reached the results page")

installer = (OVERLAY / "usr/local/sbin/aither-install-desktop").read_text(encoding="utf-8")
require("gir1.2-webkit2-4.1" in installer and "python3-gi" in installer,
        "Desktop installer is missing Aither Web's GTK/WebKit runtime dependencies")
require("firefox-esr" not in installer, "Desktop installer still installs Firefox ESR")
require("/usr/local/bin/aither-web" in installer,
        "Desktop installer does not set the Aither Web launcher executable")
require("aitherSearch.postMessage" in start_page,
        "Aither start page is not connected to the native search bridge")
print("PASS: Aither Search parser, HTML escaping, URL filtering, and search bridge")
print("PASS: installer provisions WebKit/GTK and does not install Firefox")



import importlib.machinery
import importlib.util

# Verify the registered aither:// URL protocol and its allowlisted dispatcher.
AITHER_URL = OVERLAY / "usr/local/bin/aither-url"
AITHER_URL_DESKTOP = OVERLAY / "usr/share/applications/aither-url-handler.desktop"
URL_MIME = OVERLAY / "etc/xdg/mimeapps.list"
url_source = AITHER_URL.read_text(encoding="utf-8")
compile(url_source, str(AITHER_URL), "exec")
url_loader = importlib.machinery.SourceFileLoader("aither_url_test", str(AITHER_URL))
url_spec = importlib.util.spec_from_loader("aither_url_test", url_loader)
url_module = importlib.util.module_from_spec(url_spec)
url_loader.exec_module(url_module)
require(url_module.resolve("aither://settings") == ["/usr/local/bin/aither-settings"],
        "aither://settings must open Aither Settings")
require(url_module.resolve("aither://app/clock") == ["/usr/local/bin/aither-clock"],
        "aither://app/clock must open Aither Clock")
require(url_module.resolve("aither://search?q=hello") == ["/usr/local/bin/aither-web", "hello"],
        "aither://search must open Aither Web search")
require(url_module.resolve("aither://open?url=https%3A%2F%2Fexample.com") == ["/usr/local/bin/aither-web", "https://example.com"],
        "aither://open must pass through safe HTTP(S) destinations")
for unsafe in ("https://example.com", "aither://open?url=file%3A%2F%2F%2Fetc%2Fpasswd", "aither://unknown"):
    try:
        url_module.resolve(unsafe)
    except ValueError:
        pass
    else:
        raise AssertionError(f"Aither URL handler accepted an unsafe or unknown URL: {unsafe}")
require(AITHER_URL_DESKTOP.is_file() and "x-scheme-handler/aither;" in AITHER_URL_DESKTOP.read_text(encoding="utf-8"),
        "Aither desktop URL scheme registration is missing")
require("x-scheme-handler/aither=aither-url-handler.desktop;" in URL_MIME.read_text(encoding="utf-8"),
        "Aither URL scheme is not registered as the default handler")
require("aither-url" in (OVERLAY / "usr/local/sbin/aither-install-desktop").read_text(encoding="utf-8"),
        "Aither URL dispatcher is not installed executable")
print("PASS: secure aither:// protocol registration and built-in app routing")

# Verify the official Aither OS release checker and Settings integration.
import importlib.util
UPDATE_CHECK = OVERLAY / "usr/local/lib/aither/update_check.py"
SETTINGS = OVERLAY / "usr/local/bin/aither-settings"
update_source = UPDATE_CHECK.read_text(encoding="utf-8")
settings_source = SETTINGS.read_text(encoding="utf-8")
compile(update_source, str(UPDATE_CHECK), "exec")
compile(settings_source, str(SETTINGS), "exec")
spec = importlib.util.spec_from_file_location("aither_update_check_test", UPDATE_CHECK)
update_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update_module)
release_data = update_module.parse_release({
    "tag_name": "v0.2.0",
    "name": "Aither OS 0.2.0",
    "html_url": "https://github.com/AitherNexus/AitherOS/releases/tag/v0.2.0",
    "published_at": "2027-01-01T00:00:00Z",
    "assets": [
        {
            "name": "aither-os-c201.img.xz",
            "browser_download_url": "https://github.com/AitherNexus/AitherOS/releases/download/v0.2.0/aither-os-c201.img.xz",
        },
        {
            "name": "aither-os-c201.img.xz.sha256",
            "browser_download_url": "https://github.com/AitherNexus/AitherOS/releases/download/v0.2.0/aither-os-c201.img.xz.sha256",
        },
    ],
})
require(release_data["tag"] == "v0.2.0", "Aither OS release tag was not parsed")
require(release_data["image"]["name"].endswith(".img.xz"), "Aither OS image asset was not detected")
require(release_data["checksum"]["name"].endswith(".sha256"), "Aither OS checksum asset was not detected")
try:
    update_module.parse_release({
        "tag_name": "v9",
        "html_url": "https://evil.example/releases/tag/v9",
        "assets": [],
    })
except update_module.UpdateCheckError:
    pass
else:
    raise AssertionError("Aither OS update checker accepted a release page from an untrusted host")
require("check_latest_release" in settings_source and "threading.Thread" in settings_source,
        "Aither Settings does not check releases asynchronously")
require("Check for Aither OS updates" in settings_source,
        "Aither Settings is missing its dedicated Aither OS update control")
require("Open downloads" in settings_source,
        "Aither Settings is missing its release/download action")
require("Debian package updates" not in settings_source,
        "Aither Settings must not offer Debian package updates")
require("apt-get" not in settings_source and "system_update.py" not in settings_source,
        "Aither Settings must not invoke the Debian package updater")
require("Check for Aither OS updates" in settings_source and "Open downloads" in settings_source,
        "Aither OS-only update controls are missing")

# Verify first-boot enters Aither setup and then switches to the Aither-branded
# local-account greeter instead of leaving the Debian bootstrap login active.
FIRST_BOOT = OVERLAY / "etc/boot2deb/first-boot.d/30-aither-desktop"
CREATE_ACCOUNT = OVERLAY / "usr/local/sbin/aither-create-account"
ACCOUNT_ADMIN = OVERLAY / "usr/local/lib/aither/account_admin.py"
GREETER_BRANDING = OVERLAY / "etc/lightdm/lightdm-gtk-greeter.conf"
LOGIN_LOGO = OVERLAY / "usr/share/pixmaps/aither-login.svg"
first_boot_source = FIRST_BOOT.read_text(encoding="utf-8")
create_account_source = CREATE_ACCOUNT.read_text(encoding="utf-8")
account_admin_source = ACCOUNT_ADMIN.read_text(encoding="utf-8")
ast.parse(create_account_source, filename=str(CREATE_ACCOUNT))
ast.parse(account_admin_source, filename=str(ACCOUNT_ADMIN))
require("'autologin-user=debian'" in first_boot_source,
        "First boot must temporarily sign in to launch Aither setup")
require("'autologin-session=aither'" in first_boot_source,
        "Bootstrap login must start the Aither session")
require("'greeter-session=aither-greeter'" in first_boot_source,
        "First boot must select the native Aither Login greeter")
require("/usr/local/bin/aither-greeter" in first_boot_source,
        "First boot must make the native Aither Login executable")
require(GREETER_BRANDING.is_file() and LOGIN_LOGO.is_file(),
        "Aither-branded LightDM greeter assets are missing")
greeter_config = GREETER_BRANDING.read_text(encoding="utf-8")
require("background=#211735" in greeter_config and "logo=/usr/share/pixmaps/aither-login.svg" in greeter_config,
        "LightDM greeter does not use Aither branding")
USER_LIST = OVERLAY / "etc/lightdm/users.conf"
user_list_source = USER_LIST.read_text(encoding="utf-8")
require("hidden-users=nobody nobody4 noaccess debian" in user_list_source,
        "LightDM must hide the Debian bootstrap account")
require("minimum-uid=1000" in user_list_source,
        "LightDM user chooser must exclude system accounts")
require('"autologin-user=debian"' not in create_account_source,
        "Personal account setup must disable bootstrap auto-login")
require('"user-session=aither\\n"' in create_account_source,
        "Personal account setup must select the Aither session")
require('["usermod", "--lock", "debian"]' in create_account_source,
        "Personal account setup must lock the temporary Debian bootstrap account")
require('"greeter-session=aither-greeter\\n"' in create_account_source,
        "Personal account setup must select native Aither Login")
require('"greeter-show-manual-login=true\\n"' in create_account_source,
        "Aither login screen must allow entering a local username")
require('"greeter-hide-users=false\\n"' in create_account_source,
        "Aither login screen must show the account chooser")
require('entry.pw_name not in ("nobody", "debian")' in settings_source,
        "Aither Settings must not list the retired Debian bootstrap account")
print("PASS: first-run bootstrap, Aither-branded login, personal account activation, and Debian account retirement")


# Verify Aither Home's Settings shortcuts resolve by app identity rather than
# a fragile list index, and that the full built-in app set is discoverable.
home_source = (OVERLAY / "usr/local/bin/aither-home").read_text(encoding="utf-8")
require("def settings_app():" in home_source,
        "Aither Home needs a stable Settings app lookup")
require("APPS[1]" not in home_source,
        "Aither Home contains a positional Settings shortcut that can launch the wrong app")
for app_name in ("Clock", "Calculator", "Calendar", "Photos", "Screenshots", "Text Editor"):
    require(f'("{app_name}",' in home_source,
            f"Aither Home app launcher is missing {app_name}")
require("available_h = max(70, panel_h - 168)" in home_source,
        "Aither Home app tiles do not adapt to the available screen height")

print("PASS: Aither OS release metadata, trusted GitHub URLs, and OS-only Settings updates")

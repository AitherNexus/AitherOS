# Opening applications in Aither OS

Aither Files associates supported application files with the Aither Package Handler. Double-click a supported file to start the appropriate action.

## Supported extensions

| Extension | Double-click behavior |
| --- | --- |
| `.aither` | Installs the Aither package in the current user's `~/.local/opt/<id>` directory, then launches its manifest entrypoint. |
| `.deb` | Requests administrator approval, installs the Debian package with APT, and makes its desktop launcher available when provided by the package. |
| `.apk` | Installs to a connected Android device through ADB. Running Android apps locally requires an Android runtime, which is not included in the C201PA build. |
| `.exe` | Attempts to launch through Wine when Wine is installed. Compatibility and CPU architecture must match; most Windows x86/x64 applications cannot run on the ARMv7 C201PA. |

The handler asks for confirmation before installing or running downloaded executable content. Never run packages from sources you do not trust.

## Aither package format

A `.aither` file is a ZIP archive with a root-level `manifest.json` and the app's files. Example:

```json
{
  "id": "hello-world",
  "name": "Hello World",
  "version": "1.0.0",
  "entrypoint": "bin/hello-world"
}
```

The entrypoint must be a relative path inside the package. The executable must be built for the target operating system and CPU architecture (Debian ARMv7/armhf for the first ASUS C201PA target). The installer rejects unsafe app IDs, absolute paths, and archive paths containing parent-directory traversal.

After installation, Aither OS launches the entrypoint. A package may include additional assets and libraries alongside it.

## Built-in Aither AI application

Aither OS builds `apps/aither-ai/` into `aither-ai.aither` during image assembly and includes it at `/usr/local/share/aither/packages/aither-ai.aither`. The Aither Home launcher runs `/usr/local/bin/aither-ai`: on first launch it installs that package with the normal `.aither` handler; subsequent launches run the installed package entrypoint. The bundled app opens Aither AI in a separate Firefox window at `https://aitherai.pages.dev`.

To build bundled packages manually, run `python3 scripts/build-builtin-aither-apps.py`. The script writes packages to `overlay/usr/local/share/aither/packages/` by default.

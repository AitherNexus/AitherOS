#!/usr/bin/env python3
"""Read-only checker for official Aither OS GitHub releases."""
import json
import urllib.error
import urllib.request

RELEASE_URL = "https://api.github.com/repos/AitherNexus/AitherOS/releases/latest"
RELEASES_URL = "https://github.com/AitherNexus/AitherOS/releases"


class UpdateCheckError(Exception):
    pass


def parse_release(payload):
    """Validate release metadata and return safe display/download links."""
    if not isinstance(payload, dict):
        raise UpdateCheckError("The release service returned invalid data.")
    tag = str(payload.get("tag_name") or "").strip()
    title = str(payload.get("name") or tag).strip()
    page = str(payload.get("html_url") or "")
    if not tag or not page.startswith("https://github.com/AitherNexus/AitherOS/releases/"):
        raise UpdateCheckError("The release information is incomplete or not from Aither OS.")
    assets = payload.get("assets")
    if not isinstance(assets, list):
        assets = []
    image = None
    checksum = None
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "")
        url = str(asset.get("browser_download_url") or "")
        if not url.startswith("https://github.com/AitherNexus/AitherOS/releases/download/"):
            continue
        if name.endswith(".img.xz"):
            image = {"name": name, "url": url}
        elif name.endswith(".img.xz.sha256"):
            checksum = {"name": name, "url": url}
    return {
        "tag": tag,
        "title": title or tag,
        "page": page,
        "published": str(payload.get("published_at") or ""),
        "image": image,
        "checksum": checksum,
    }


def check_latest_release(timeout=12):
    request = urllib.request.Request(
        RELEASE_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AitherOS-Update-Checker",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(512 * 1024 + 1)
        if len(raw) > 512 * 1024:
            raise UpdateCheckError("The release response was unexpectedly large.")
        return parse_release(json.loads(raw.decode("utf-8")))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise UpdateCheckError(f"GitHub returned HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpdateCheckError("Could not reach GitHub. Check your internet connection.") from exc
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise UpdateCheckError("The release service returned unreadable data.") from exc


if __name__ == "__main__":
    import sys
    try:
        release = check_latest_release()
    except UpdateCheckError as exc:
        print(f"ERROR: {exc}")
        raise SystemExit(1)
    if release is None:
        print("NO_RELEASE")
    else:
        print(json.dumps(release, sort_keys=True))

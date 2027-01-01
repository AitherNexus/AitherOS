#!/usr/bin/env python3
"""Build bundled Aither OS applications into .aither ZIP packages."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "apps"


def build_package(source: Path, output_dir: Path) -> Path:
    manifest_path = source / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    app_id = str(manifest.get("id", ""))
    entrypoint = str(manifest.get("entrypoint", ""))
    rel = PurePosixPath(entrypoint)
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,63}", app_id):
        raise ValueError(f"Invalid app id in {manifest_path}")
    if not entrypoint or rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"Unsafe entrypoint in {manifest_path}")
    target = source.joinpath(*rel.parts).resolve()
    if not target.is_file() or source.resolve() not in target.parents:
        raise ValueError(f"Missing package entrypoint: {target}")
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"{app_id}.aither"
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2) + "\n")
        for file in sorted(source.rglob("*")):
            if file.is_file() and file != manifest_path:
                archive.write(file, file.relative_to(source).as_posix())
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "overlay/usr/local/share/aither/packages")
    args = parser.parse_args()
    built = []
    for source in sorted(SOURCE_ROOT.iterdir()):
        if source.is_dir() and (source / "manifest.json").is_file():
            built.append(build_package(source, args.output_dir))
    if not built:
        raise SystemExit("No built-in Aither app manifests were found.")
    for package in built:
        print(f"Built {package.name} ({package.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

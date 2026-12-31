#!/usr/bin/env python3
"""Validate existing PNG reference sheets and package them without editing images."""

import argparse
import json
import os
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image


def entry_name(value):
    if not isinstance(value, str) or not value or value in {".", ".."}:
        raise ValueError("Each image needs a nonempty filename")
    if "/" in value or "\\" in value or "\x00" in value:
        raise ValueError("Archive entries must be plain filenames")
    if not value.lower().endswith(".png"):
        raise ValueError("Archive image filenames must end in .png")
    return value


def package(manifest_path, notes_path, output_path, overwrite=False):
    manifest_path = Path(manifest_path).expanduser().resolve()
    notes_path = Path(notes_path).expanduser().resolve()
    output_path = Path(output_path).expanduser().resolve()
    if output_path.suffix.lower() != ".zip":
        raise ValueError("Output must be a ZIP file")
    if output_path.exists() and not overwrite:
        raise FileExistsError("Output exists; choose a new name or use --overwrite")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, list) or not manifest:
        raise ValueError("Manifest must be a nonempty ordered array")
    notes = notes_path.read_text(encoding="utf-8")
    if not notes.strip():
        raise ValueError("Modeling notes must not be empty")

    sheets = []
    seen = set()
    for item in manifest:
        if not isinstance(item, dict):
            raise ValueError("Each manifest item must contain source and name")
        name = entry_name(item.get("name"))
        if name.casefold() in seen:
            raise ValueError("Duplicate archive image name: " + name)
        seen.add(name.casefold())
        source_value = item.get("source")
        if not isinstance(source_value, str) or not source_value:
            raise ValueError("Each image needs a source path")
        source = Path(source_value).expanduser()
        if not source.is_absolute():
            source = manifest_path.parent / source
        source = source.resolve()
        with Image.open(source) as image:
            if image.format != "PNG":
                raise ValueError("Source is not a PNG: " + str(source))
            width, height = image.size
            mode = image.mode
            image.verify()
        sheets.append({"source": str(source), "name": name,
                       "width": width, "height": height, "mode": mode})

    output_path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(prefix=".model-pack-", suffix=".zip",
                                         dir=output_path.parent)
    os.close(handle)
    temporary = Path(temp_name)
    try:
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
            for sheet in sheets:
                archive.write(sheet["source"], arcname=sheet["name"])
            archive.writestr("00_modeling_notes.md", notes)
        expected = [sheet["name"] for sheet in sheets] + ["00_modeling_notes.md"]
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None or archive.namelist() != expected:
                raise ValueError("Archive integrity or entry validation failed")
        if output_path.exists() and not overwrite:
            raise FileExistsError("Output appeared during packaging; use a new name")
        os.replace(temporary, output_path)
    finally:
        if temporary.exists():
            temporary.unlink()
    return {"output": str(output_path), "size_bytes": output_path.stat().st_size,
            "image_count": len(sheets), "entries": expected,
            "sheets": sheets, "validated": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--notes", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    result = package(args.manifest, args.notes, args.output, args.overwrite)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

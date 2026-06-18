#!/usr/bin/env python3
"""Quick-Stills-PowerGrade — duplicate PowerGrades with label thumbnails."""

import sys
from pathlib import Path


def _bootstrap_import_path() -> None:
    script_file = globals().get("__file__")
    candidates = []
    if script_file:
        candidates.append(Path(script_file).resolve().parent / "lib")
    candidates.append(
        Path.home()
        / "Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Color/lib"
    )
    for candidate in candidates:
        if (candidate / "powergrade_batch.py").exists():
            sys.path.insert(0, str(candidate))
            return


def main() -> None:
    _bootstrap_import_path()
    from powergrade_batch import (
        connect_resolve,
        duplicate_powergrades_with_labels,
        get_gallery,
        require_color_page,
        validate_powergrade_album,
    )

    resolve = connect_resolve()
    if not resolve:
        print("ERROR: Could not connect to DaVinci Resolve Studio.")
        print("Make sure Resolve is running and external scripting is enabled.")
        return

    try:
        require_color_page(resolve)
        gallery = get_gallery(resolve)
        result = duplicate_powergrades_with_labels(gallery, validate_powergrade_album(gallery))
        print(f"\nDone. {result.succeeded}/{result.total} duplicated into '{result.dest_album_name}'.")
        if result.failed:
            print(f"{result.failed} item(s) failed.")
            print("\n".join(result.errors))
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}")


if __name__ == "__main__":
    main()

"""Connect to Resolve and duplicate PowerGrades with label thumbnails."""

from __future__ import annotations

import os
import shutil
import socket
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from label_image import render_label_png

DEST_SUFFIX = " — Quick Stills"
THUMB_SIZE = (1920, 1080)


@dataclass
class BatchResult:
    dest_album_name: str
    total: int = 0
    succeeded: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)


def _setup_resolve_env() -> None:
    if sys.platform == "darwin":
        api = "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/"
        lib = (
            "/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/"
            "Fusion/fusionscript.so"
        )
    elif sys.platform == "win32":
        api = os.path.join(
            os.environ.get("PROGRAMDATA", ""),
            "Blackmagic Design",
            "DaVinci Resolve",
            "Support",
            "Developer",
            "Scripting",
        )
        lib = os.path.join(
            os.environ.get("PROGRAMFILES", ""),
            "Blackmagic Design",
            "DaVinci Resolve",
            "fusionscript.dll",
        )
    else:
        api = "/opt/resolve/Developer/Scripting/"
        lib = "/opt/resolve/libs/Fusion/fusionscript.so"

    os.environ.setdefault("RESOLVE_SCRIPT_API", api)
    os.environ.setdefault("RESOLVE_SCRIPT_LIB", lib)
    modules = os.path.join(os.environ["RESOLVE_SCRIPT_API"], "Modules")
    if modules not in sys.path:
        sys.path.insert(0, modules)


def connect_resolve():
    _setup_resolve_env()
    import DaVinciResolveScript as dvr_script

    resolve = dvr_script.scriptapp("Resolve")
    if resolve:
        return resolve
    if sys.platform != "darwin":
        return None

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return dvr_script.scriptapp("Resolve", sock.getsockname()[0])
    except OSError:
        return None


def require_color_page(resolve) -> None:
    if resolve.GetCurrentPage() != "color":
        if not resolve.OpenPage("color"):
            raise RuntimeError("Could not switch to the Color page.")
        print("Switched to Color page.")


def get_gallery(resolve):
    project = resolve.GetProjectManager().GetCurrentProject()
    if not project:
        raise RuntimeError("No project is open.")
    gallery = project.GetGallery()
    if not gallery:
        raise RuntimeError("Gallery is not available in the current project.")
    return gallery


def validate_powergrade_album(gallery):
    source = gallery.GetCurrentStillAlbum()
    if not source:
        raise RuntimeError(
            "No Gallery album is selected. Click a PowerGrade album in the Gallery first."
        )

    source_name = gallery.GetAlbumName(source) or ""
    pg_names = {
        gallery.GetAlbumName(album) or ""
        for album in (gallery.GetGalleryPowerGradeAlbums() or [])
    }
    if source_name not in pg_names:
        raise RuntimeError(
            "The selected Gallery album is not a PowerGrade album. "
            "Select a PowerGrade album (not a Stills album) and run again."
        )

    stills = source.GetStills() or []
    if not stills:
        raise RuntimeError("The selected PowerGrade album is empty.")
    return source


def _album_name(gallery, album) -> str:
    return gallery.GetAlbumName(album) or "PowerGrade Album"


def _unique_dest_name(gallery, source_name: str) -> str:
    existing = {
        _album_name(gallery, album)
        for album in (gallery.GetGalleryPowerGradeAlbums() or [])
    }
    name = f"{source_name}{DEST_SUFFIX}"
    if name not in existing:
        return name
    n = 2
    while f"{name} ({n})" in existing:
        n += 1
    return f"{name} ({n})"


def _create_destination_album(gallery, source):
    source_name = _album_name(gallery, source)
    dest_name = _unique_dest_name(gallery, source_name)
    dest = gallery.CreateGalleryPowerGradeAlbum()
    if not dest:
        raise RuntimeError("Could not create a new PowerGrade album.")
    if not gallery.SetAlbumName(dest, dest_name):
        raise RuntimeError(f"Could not name the new album '{dest_name}'.")
    return dest, dest_name


def _export_drx(album, still, tmp_dir: Path, prefix: str) -> Path:
    if not album.ExportStills([still], str(tmp_dir), prefix, "drx"):
        raise RuntimeError("ExportStills returned False.")
    drx_files = list(tmp_dir.glob("*.drx"))
    if not drx_files:
        raise RuntimeError("No DRX file was exported.")
    return max(drx_files, key=lambda path: path.stat().st_mtime)


def duplicate_powergrades_with_labels(gallery, source) -> BatchResult:
    source_name = _album_name(gallery, source)
    dest, dest_name = _create_destination_album(gallery, source)
    stills = source.GetStills() or []
    result = BatchResult(dest_album_name=dest_name, total=len(stills))
    width, height = THUMB_SIZE

    print(f"Source album: {source_name} ({len(stills)} PowerGrades)")
    print(f"Destination album: {dest_name}")
    gallery.SetCurrentStillAlbum(source)

    for index, still in enumerate(stills):
        label = source.GetLabel(still) or f"PowerGrade {index + 1}"
        tmp_dir = Path(tempfile.mkdtemp(prefix="quick_stills_"))
        try:
            drx = _export_drx(source, still, tmp_dir, f"qsp_{index:03d}")
            render_label_png(label, width, height, drx.with_suffix(".png"))

            gallery.SetCurrentStillAlbum(dest)
            before = len(dest.GetStills() or [])
            if not dest.ImportStills([str(drx)]):
                raise RuntimeError("ImportStills returned False.")
            if len(dest.GetStills() or []) <= before:
                raise RuntimeError("Import did not add a new PowerGrade.")

            dest.SetLabel(dest.GetStills()[-1], label)
            result.succeeded += 1
            print(f"  [{index + 1}/{len(stills)}] OK: {label}")
        except Exception as exc:  # noqa: BLE001
            result.failed += 1
            message = f"  [{index + 1}/{len(stills)}] FAIL: {label} — {exc}"
            result.errors.append(message)
            print(message)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    gallery.SetCurrentStillAlbum(dest)
    return result

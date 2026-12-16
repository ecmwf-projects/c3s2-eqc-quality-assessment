"""Preview the book with live reload while you edit it.

Runs `jupyter-book start` on the pre-built copy of the repository and keeps that copy
up to date: when files in a folder change, the folder is pre-built again and the
files that differ are copied over, so Jupyter Book rebuilds those pages.
"""

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import ModuleType

SKIPPED_FOLDERS = {"__MACOSX", "__pycache__", "_build"}


def load_pre_build() -> ModuleType:
    path = Path(__file__).with_name("pre-build.py")
    spec = importlib.util.spec_from_file_location("pre_build", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def snapshot(source: Path, target: Path) -> dict[Path, int]:
    """Modification times of the files the pre-build copies, by relative path."""
    files = {}
    for folder, subfolders, names in os.walk(source):
        subfolders[:] = [
            name
            for name in subfolders
            if not name.startswith(".")
            and name not in SKIPPED_FOLDERS
            and Path(folder, name).resolve() != target
        ]
        for name in names:
            if not name.startswith("."):
                path = Path(folder, name)
                try:
                    files[path.relative_to(source)] = path.stat().st_mtime_ns
                except FileNotFoundError:  # removed since listing, e.g. by git checkout
                    continue
    return files


def update_folder(
    source: Path, target: Path, folder: Path, pre_build: ModuleType, disclaimer: bool
) -> None:
    """Pre-build one folder again and copy the files that changed into the target."""
    with tempfile.TemporaryDirectory() as staging_root:
        staged = Path(staging_root, folder)
        staged.mkdir(parents=True, exist_ok=True)
        failed = False
        if (source / folder).is_dir():
            for path in (source / folder).iterdir():
                if path.is_file() and not path.name.startswith("."):
                    try:
                        shutil.copy2(path, staged / path.name)
                    except FileNotFoundError:  # removed since listing
                        continue
            for path in sorted(staged.glob("*.ipynb")):
                try:
                    pre_build.convert_notebook(
                        path=path, root=Path(staging_root), disclaimer=disclaimer
                    )
                except Exception as error:
                    message = str(error).removeprefix(f"{path}: ")
                    print(
                        f"Could not pre-build {folder / path.name}: {message}. "
                        f"Keeping the previous version of {folder} until it is fixed.",
                        flush=True,
                    )
                    failed = True
        if failed:
            # Keep serving the last version of the folder that worked, with its images
            return

        destination = target / folder
        destination.mkdir(parents=True, exist_ok=True)
        names = {path.name for path in staged.iterdir() if path.is_file()}
        for name in sorted(names):
            new, old = staged / name, destination / name
            if not old.is_file() or old.read_bytes() != new.read_bytes():
                shutil.copy2(new, old)
                print(f"Updated {folder / name}", flush=True)
        for old in destination.iterdir():
            if old.is_file() and not old.name.startswith(".") and old.name not in names:
                old.unlink()
                print(f"Removed {folder / old.name}", flush=True)


def main(source: Path, target: Path, disclaimer: bool) -> int:
    source, target = source.resolve(), target.resolve()
    pre_build = load_pre_build()
    server = subprocess.Popen(
        [sys.executable, "-m", "jupyter_book", "start"], cwd=target
    )
    files = snapshot(source, target)
    interrupted = False
    try:
        while server.poll() is None:
            time.sleep(1)
            current = snapshot(source, target)
            changed = current.keys() ^ files.keys() | {
                path
                for path in current.keys() & files.keys()
                if current[path] != files[path]
            }
            for folder in sorted({path.parent for path in changed}):
                update_folder(source, target, folder, pre_build, disclaimer)
            files = current
    except KeyboardInterrupt:
        interrupted = True
    finally:
        # Ctrl+C also reaches Jupyter Book, which stops on its own
        if not interrupted:
            server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
    return 0 if interrupted else server.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--disclaimer", action=argparse.BooleanOptionalAction)
    args = parser.parse_args()
    sys.exit(main(args.source, args.target, bool(args.disclaimer)))

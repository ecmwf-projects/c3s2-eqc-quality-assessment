"""Make Jupyter Book use the full file name in the URL of every page.

MyST cuts page URLs to the first 50 characters of the file name, and numbers pages
whose names then match (`-1`, `-2`, ...) in alphabetical order. URLs would then
change whenever a notebook with a similar name is added or removed, and they would
not contain the full notebook name, which the CIM cross-checks rely on.

MyST has no setting for this (https://github.com/jupyter-book/mystmd/issues/2316),
so this removes the limit from the installed Jupyter Book. If a new version of
Jupyter Book changes that code, this script fails instead of letting the build use
different URLs, and post-build.py checks the URL of every page it publishes.
"""

import importlib.metadata
import importlib.util
import re
import sys
from pathlib import Path

LIMITED = re.compile(rb"^(var title2name = .*)\.slice\(0, 50\);$", re.M)
MARKER = b" // Full length, see scripts/patch-jupyter-book.py"
PATCHED = re.compile(rb"^var title2name = .*;" + re.escape(MARKER) + b"$", re.M)


def main() -> None:
    spec = importlib.util.find_spec("jupyter_book")
    assert spec and spec.origin
    path = Path(spec.origin).with_name("dist") / "jupyter-book.cjs"
    code = path.read_bytes()
    if len(PATCHED.findall(code)) == 1 and not LIMITED.search(code):
        return
    code, count = LIMITED.subn(rb"\1;" + MARKER, code)
    if count != 1:
        version = importlib.metadata.version("jupyter-book")
        sys.exit(
            f"Could not find where Jupyter Book {version} limits page URLs to 50 "
            f"characters in {path}. Without this patch, notebook URLs would change: "
            "update scripts/patch-jupyter-book.py for this version."
        )
    # Replace the file rather than write into it: uv may have hard-linked it to its cache
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_bytes(code)
    temporary.replace(path)


if __name__ == "__main__":
    main()

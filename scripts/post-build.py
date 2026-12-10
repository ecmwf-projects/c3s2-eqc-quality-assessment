"""Redirect the Jupyter Book 1 page URLs to the pages built by Jupyter Book 2.

Jupyter Book 1 published `Path/To/notebook.html`, which the CDS and other sites link
to. MyST derives lowercase URLs from the file names instead.

Also checks that every page has the URL of its file name, so URLs stay the same
between builds (see patch-jupyter-book.py).
"""

import argparse
import html
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any

REDIRECT = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Redirecting…</title>
<link rel="canonical" href="{url}">
<meta http-equiv="refresh" content="0; url={url}">
<script>location.replace({url_js} + location.search + location.hash)</script>
</head>
<body><a href="{url}">Redirecting…</a></body>
</html>
"""


def load_pages(html_dir: Path) -> list[dict[str, Any]]:
    pages = []
    for page_path in html_dir.glob("*.json"):
        page = json.loads(page_path.read_text())
        if isinstance(page, dict) and "location" in page:
            pages.append(page)
    return pages


def expected_url(location: str) -> str:
    """Return the folders and name of the file, lowercase, with `-` between words."""
    parts = PurePosixPath(location.lstrip("/")).with_suffix("").parts
    return "/".join(
        re.sub("[^a-z0-9]+", "-", part.lower()).strip("-") for part in parts
    )


def check_urls(pages: list[dict[str, Any]]) -> None:
    wrong = []
    for page in pages:
        url = page["slug"].replace(".", "/")
        expected = expected_url(page["location"])
        if url not in {"index", expected}:
            wrong.append(f"  {page['location']}: {url} instead of {expected}")
    if wrong:
        sys.exit(
            "These pages did not get the URL of their file name:\n"
            + "\n".join(sorted(wrong))
            + "\nIf Jupyter Book changed how it makes URLs, update "
            "scripts/patch-jupyter-book.py. Otherwise, rename the files."
        )


def write_redirects(html_dir: Path, pages: list[dict[str, Any]]) -> None:
    for page in pages:
        old = html_dir / Path(page["location"].lstrip("/")).with_suffix(".html")
        new = html_dir / (
            "" if page["slug"] == "index" else page["slug"].replace(".", "/")
        )
        if old.exists():
            raise FileExistsError(f"{old} would overwrite a page")
        url = os.path.relpath(new, old.parent) + "/"
        old.parent.mkdir(parents=True, exist_ok=True)
        old.write_text(REDIRECT.format(url=html.escape(url), url_js=json.dumps(url)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("html_dir", type=Path)
    args = parser.parse_args()
    pages = load_pages(args.html_dir)
    check_urls(pages)
    write_redirects(args.html_dir, pages)

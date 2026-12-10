"""Check that Jupyter Book gives pages the full file name as URL.

Builds a small book with pages whose file names share their first 50 characters,
which MyST would otherwise cut and number, and checks their URLs as post-build.py
does. The preview of a pull request that only updates Jupyter Book builds no
notebooks with long names, so this is what catches a change in such an update.
"""

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path
from types import ModuleType

FOLDER = "Climate_Projections/CMIP6"
NAMES = [f"climate_projections-cmip6_climate-impact-indicators_q0{n}" for n in (1, 2)]
MYST_YML = f"""version: 1
project:
  toc:
  - file: intro.md
  - pattern: {FOLDER}/*.md
site:
  template: book-theme
  options:
    folders: true
"""


def load_post_build() -> ModuleType:
    path = Path(__file__).with_name("post-build.py")
    spec = importlib.util.spec_from_file_location("post_build", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    post_build = load_post_build()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "myst.yml").write_text(MYST_YML)
        (root / "intro.md").write_text("# Intro\n")
        (root / FOLDER).mkdir(parents=True)
        for name in NAMES:
            (root / FOLDER / f"{name}.md").write_text(f"# {name}\n")
        subprocess.run(
            [sys.executable, "-m", "jupyter_book", "build", "--site"],
            cwd=root,
            check=True,
        )
        pages = post_build.load_pages(root / "_build" / "site" / "content")
        locations = {page["location"] for page in pages}
        missing = {f"/{FOLDER}/{name}.md" for name in NAMES} - locations
        if missing:
            sys.exit(f"The test book has no pages for {', '.join(sorted(missing))}")
        post_build.check_urls(pages)
    print("Pages have the full file name as URL")


if __name__ == "__main__":
    main()

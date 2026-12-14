"""Summarise the checks and the book build as markdown for the job summary and the PR.

Usage: qa-summary.py checks LABEL:OUTCOME=PATH [LABEL:OUTCOME=PATH ...]
       qa-summary.py build OUTCOME PATH

"checks" reads pre-commit logs and lists the hooks that failed, each with a hint from
HINTS and the end of its output. "build" reads the log of the book build and lists its
warnings and errors. OUTCOME is the outcome of the step that wrote the log: if it is
"failure" and the log shows no cause, the end of the log is shown instead. The logs are
controlled by the pull request author, so everything taken from them is shown as code
and the output is capped in size.
"""

import html
import os
import re
import sys
from pathlib import Path

# What a failed hook means for the author of a notebook, by hook id
HINTS = {
    "fix-markdown-strings": (
        "Headings, links, or the statement box differ from the template."
        " Common issues are incorrect header titles and non-DOI links."
        " This can be resolved automatically by running `make qa` locally."
    ),
    "nbstripout": (
        "The notebook has empty cells or metadata that are not kept in the repository."
        " This can be resolved automatically by running `make qa` locally."
    ),
    "validate-headings": (
        "The headings do not follow `templates/template_instructions.md`."
        " Common issues are high-level headers with numbers, or missing heading levels"
        " (e.g. going from ## to #### without ### inbetween)."
        " This must be resolved manually."
    ),
    "validate-references": (
        "A reference such as `[[1]]` links to different targets in different places."
        " This must be resolved manually."
    ),
    "validate-filenames": (
        "The file name or folder does not follow the naming convention in the README"
        " (data-type_dataset-id-from-cds_attribute_q0N.ipynb)."
        " This must be resolved manually."
    ),
    "check-notebook-links": (
        "A link could not be reached. Manually correct it in the notebook, or add it to `exclude` in"
        " `lychee.toml` if it only fails on GitHub (i.e. you were able to access it from your computer)."
        " This must be resolved manually."
    ),
    "validate-images": (
        "An external image included in this notebook is no longer available."
        " Update the link (if it has been moved), replace it with a different image, or remove it."
        " This must be resolved manually."
    ),
    "validate-dois": (
        "A DOI does not resolve. This is usually caused by a typo or a formatting error."
        " Check if you are able to access the problematic DOI from your computer,"
        " and fix the formatting issue if you can find it."
        " This must be resolved manually."
    ),
}
MODIFIED_HINT = "This check corrects the files itself."
FOOTER = "To fix: run `make qa`, commit the files it changes and correct the rest.\n"

MAX_LINES, MAX_CHARS, MAX_FILES = 40, 300, 20
# A comment holds 65536 characters, and the two summaries share it
MAX_BYTES = {"checks": 45_000, "build": 15_000}
TRUNCATED = "\nOutput truncated, see the job log.\n\n"
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
# Same lines as `(.+?)\.{3,}(\(no files to check\))?(Passed|Failed|Skipped)`, but the
# greedy name keeps matching linear on long runs of dots
STATUS = re.compile(
    r"(?P<name>.*[^.])\.{3,}(?:\(no files to check\))?(?P<status>Passed|Failed|Skipped)"
)
# The diff printed by --show-diff-on-failure follows these lines
END = {"pre-commit hook(s) made changes.", "All changes made by hooks:"}
DIFF = re.compile(r"diff --git a/(.+) b/\1")
HOOK_ID = re.compile(r"- hook id: (.+)")
MODIFIED = "- files were modified by this hook"
BOOKKEEPING = re.compile(rf"- (?:hook id: .+|exit code: \d+|duration: .*)|{MODIFIED}")
# Sphinx reports problems as "path:line: WARNING: message"
PROBLEM = re.compile(r".*\b(?:WARNING|ERROR|CRITICAL): .*")
BUILD_DIR = re.compile(r"\S*/_pre_build/")


def read(path: Path) -> str:
    try:
        text = path.read_bytes().decode(errors="replace")
    except OSError:
        return ""
    return ANSI.sub("", text).replace("\r\n", "\n").replace("\r", "").strip("\n")


def parse(text: str) -> tuple[bool, dict[str, list[str]], list[str]]:
    """Return whether hooks ran, the output of the failed ones and the files changed."""
    ran = False
    outputs: dict[str, list[str]] = {}
    output = None
    lines = iter(text.split("\n"))
    # A hook that prints a line looking like a status or end line can add or hide
    # entries here, but not change the result of the job
    for line in lines:
        if line in END:
            break
        if match := STATUS.fullmatch(line):
            ran = True
            failed = match["status"] == "Failed"
            output = outputs.setdefault(match["name"], []) if failed else None
        elif output is not None:
            output.append(line)
    files = [match[1] for line in lines if (match := DIFF.fullmatch(line))]
    return ran, outputs, files


def code(text: str) -> str:
    """Show text as inline code, so links, images and mentions in it are not rendered."""
    ticks = "`" * (max(map(len, re.findall("`+", text)), default=0) + 1)
    return f"{ticks} {text} {ticks}"


def excerpt(lines: list[str]) -> str:
    """Fence the last lines so that nothing in them can close the code block."""
    lines = "\n".join(lines).strip("\n").split("\n")
    shown = [
        line[:MAX_CHARS] + "…" if len(line) > MAX_CHARS else line
        for line in lines[-MAX_LINES:]
    ]
    backticks = max(map(len, re.findall("`+", "\n".join(shown))), default=0)
    fence = "`" * max(3, backticks + 1)
    omitted = len(lines) - len(shown)
    note = f"{omitted} earlier lines omitted\n\n" if omitted else ""
    return f"{note}{fence}text\n" + "\n".join(shown) + f"\n{fence}\n"


def details(summary: str, lines: list[str]) -> str:
    # The blank lines make GitHub render the content as markdown again
    return f"<details><summary>{summary}</summary>\n\n{excerpt(lines)}\n</details>\n\n"


def heading(title: str) -> str:
    run = [
        os.environ.get(f"GITHUB_{key}")
        for key in ("SERVER_URL", "REPOSITORY", "RUN_ID")
    ]
    if all(run):
        title = "[{3}]({0}/{1}/actions/runs/{2})".format(*run, title)
    return f"### {title}\n\n"


def checks(args: list[str]) -> tuple[list[str], str]:
    chunks = [heading("QA checks")]
    ran = False
    failed: dict[str, list[str]] = {}
    files: dict[str, None] = {}
    crashed = []
    for arg in args:
        label, _, path = arg.partition("=")
        label, _, outcome = label.partition(":")
        text = read(Path(path))
        log_ran, outputs, log_files = parse(text)
        ran |= log_ran
        # A hook that fails in both runs is reported once
        for name, output in outputs.items():
            failed.setdefault(name, output)
        files |= dict.fromkeys(log_files)
        # pre-commit rejected its configuration, crashed, or timed out
        if (outcome == "failure" and not outputs) or (text and not log_ran):
            crashed.append((label, text))

    for name, output in failed.items():
        ids = [match[1] for line in output if (match := HOOK_ID.fullmatch(line))]
        hints = [HINTS.get(ids[0], "")] if ids else []
        if MODIFIED in output:
            hints.append(MODIFIED_HINT)
        chunks.append(f"**{code(name)} failed.** {' '.join(filter(None, hints))}\n\n")
        shown = [line for line in output if not BOOKKEEPING.fullmatch(line)]
        if any(shown):
            chunks.append(details("Output", shown))
    if files:
        shown_files = list(files)[:MAX_FILES]
        chunks.append("Files that `make qa` corrects:\n\n")
        chunks += [f"- {code(file)}\n" for file in shown_files]
        if omitted := len(files) - len(shown_files):
            chunks.append(f"- and {omitted} more\n")
        chunks.append("\n")
    for label, text in crashed:
        chunks.append(f"**The checks stopped early** ({html.escape(label)}).\n\n")
        if text:
            chunks.append(details("Output", text.split("\n")))

    if failed or crashed:
        return chunks, FOOTER
    return chunks, "All checks passed.\n" if ran else "Not run.\n"


def build(outcome: str, path: str) -> tuple[list[str], str]:
    chunks = [heading("Book build")]
    text = read(Path(path))
    problems = dict.fromkeys(
        BUILD_DIR.sub("", line) for line in text.split("\n") if PROBLEM.fullmatch(line)
    )
    if outcome != "failure":
        return chunks, "The book was built.\n" if text else "Not run.\n"
    chunks.append("**The book could not be built.**\n\n")
    if problems:
        chunks.append(excerpt(list(problems)) + "\n")
    elif text:
        chunks.append(details("Output", text.split("\n")))
    return chunks, "To reproduce: run `make build-book`.\n"


def main(args: list[str]) -> None:
    mode = args[0]
    chunks, footer = checks(args[1:]) if mode == "checks" else build(*args[1:])
    # Only whole chunks are written, so a fence or a character is never cut
    budget = MAX_BYTES[mode] - len(TRUNCATED.encode()) - len(footer.encode())
    out = b""
    for chunk in chunks:
        # A marker of pr-comment.sh in the body would let another comment overwrite it
        data = chunk.replace("<!--", "<!- -").encode()
        if len(out) + len(data) > budget:
            out += TRUNCATED.encode()
            break
        out += data
    sys.stdout.buffer.write(out + footer.encode())


if __name__ == "__main__":
    main(sys.argv[1:])

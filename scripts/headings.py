"""Handle section headings in assessments written with the old template."""

import re


def plain_headings(source: str) -> str:
    return re.sub(r"^## (?:🌍|❓|📢|📋|📈|ℹ️) ", "## ", source, flags=re.MULTILINE)

"""Handle section headings in assessments written with the old template."""

import re


def plain_headings(source: str) -> str:
    source = re.sub(r"^## (?:🌍|❓|📢|📋|📈|ℹ️) ", "## ", source, flags=re.MULTILINE)
    return re.sub(r"^## Use case: *", "## Use case\n\n", source, flags=re.MULTILINE)

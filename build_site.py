"""Make the text pages of the website from Markdown files.

MAKING_OF.md is the only copy of the "How the animations were made" text.
This script converts it to site/making-of.html, so the website and GitHub
show the same text. It uses a CommonMark parser, like GitHub does, so the
page looks the same in both places.

    uv run build_site.py
"""

import html
import re
from pathlib import Path

from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
SITE = HERE / "site"

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="robots" content="noindex">
  <link rel="stylesheet" href="style.css">
</head>
<body>
<main>
  <nav><a href="index.html">&larr; Back to the animations</a></nav>
  <article>
{body}
  </article>
</main>
</body>
</html>
"""


def build(source: str, target: str) -> None:
    text = (HERE / source).read_text(encoding="utf-8")
    match = re.search(r"^# (.+)$", text, re.MULTILINE)
    title = match.group(1).strip() if match else target
    body = MarkdownIt("commonmark").enable("table").render(text)
    out = SITE / target
    out.write_text(PAGE.format(title=html.escape(title), body=body), encoding="utf-8")
    print(f"wrote {out.relative_to(HERE)}")


if __name__ == "__main__":
    build("MAKING_OF.md", "making-of.html")

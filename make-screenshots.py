#!/usr/bin/env python3
"""Render the gallery fixtures into docs/screenshots/<name>.png, one per template,
and rewrite the README gallery between its markers.

    make-screenshots.py
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from cv_latex import available_templates, template_preamble

FIXTURES = ROOT / "tests" / "fixtures"
LETTER_TEMPLATE = "letter"
SHOTS = ROOT / "docs" / "screenshots"
README = ROOT / "README.md"
START, END = "<!-- gallery:start -->", "<!-- gallery:end -->"
COLUMNS = 3


def notice_fields(name: str) -> tuple[str, str]:
    lines = (template_preamble(name).parent / "NOTICE").read_text().splitlines()
    field = lambda key: next(line.split(":", 1)[1].strip() for line in lines if line.startswith(f"{key}:"))
    return field("Source"), field("Licence")


def fixture_for(name: str) -> Path:
    return FIXTURES / ("gallery-letter.md" if name == LETTER_TEMPLATE else "gallery-cv.md")


def screenshot(name: str, workdir: Path) -> None:
    pdf = workdir / f"{name}.pdf"
    subprocess.run([sys.executable, str(ROOT / "cv-publish.py"), "--template", name, str(fixture_for(name)), str(pdf)], check=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", "-singlefile", str(pdf), str(SHOTS / name)], check=True)


def gallery_row(names: list[str]) -> str:
    shots = [f"[![{name} template](docs/screenshots/{name}.png)](docs/screenshots/{name}.png)" for name in names]
    credits = ["[Source]({}) · {}".format(*notice_fields(name)) for name in names]
    cells = [[f"`{name}`" for name in names], [":---:"] * len(names), shots, credits]
    return "".join(f"| {' | '.join(row)} |\n" for row in cells)


def gallery(names: list[str]) -> str:
    rows = [names[first:first + COLUMNS] for first in range(0, len(names), COLUMNS)]
    return "\n".join(gallery_row(row) for row in rows)


def main() -> None:
    names = available_templates()
    with tempfile.TemporaryDirectory() as workdir:
        for name in names:
            screenshot(name, Path(workdir))
    readme = README.read_text()
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    README.write_text(f"{head}{START}\n\n{gallery(names)}\n{END}{tail}")


if __name__ == "__main__":
    main()

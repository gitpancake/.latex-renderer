#!/usr/bin/env python3
"""Render tests/fixtures/sample-cv.md under every template into docs/screenshots/<name>.png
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

FIXTURE = ROOT / "tests" / "fixtures" / "sample-cv.md"
SHOTS = ROOT / "docs" / "screenshots"
README = ROOT / "README.md"
START, END = "<!-- gallery:start -->", "<!-- gallery:end -->"


def notice_fields(name: str) -> tuple[str, str]:
    lines = (template_preamble(name).parent / "NOTICE").read_text().splitlines()
    source = lines[0].split(" of ", 1)[1].split(" (")[0].strip()
    licence = next(line.split(":", 1)[1].strip() for line in lines if line.startswith("Licence:"))
    return source, licence


def screenshot(name: str, workdir: Path) -> None:
    pdf = workdir / f"{name}.pdf"
    subprocess.run([sys.executable, str(ROOT / "cv-publish.py"), "--template", name, str(FIXTURE), str(pdf)], check=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", "-singlefile", str(pdf), str(SHOTS / name)], check=True)


def gallery(names: list[str]) -> str:
    entries = []
    for name in names:
        source, licence = notice_fields(name)
        entries.append(f"### `{name}`\n\n![{name} template](docs/screenshots/{name}.png)\n\n[Source]({source}) · {licence}\n")
    return "\n".join(entries)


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

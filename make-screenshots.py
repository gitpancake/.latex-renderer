#!/usr/bin/env python3
"""Render the CV and letter fixtures into docs/screenshots/ and rewrite the two
README galleries between their markers.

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
GALLERY_CV = FIXTURES / "gallery-cv.md"
LETTERS = FIXTURES / "letters"
LETTER_TEMPLATE = "letter"
SHOTS = ROOT / "docs" / "screenshots"
README = ROOT / "README.md"
COLUMNS = 3


def notice_fields(name: str) -> tuple[str, str]:
    lines = (template_preamble(name).parent / "NOTICE").read_text().splitlines()
    field = lambda key: next(line.split(":", 1)[1].strip() for line in lines if line.startswith(f"{key}:"))
    return field("Source"), field("Licence")


def screenshot(template: str, fixture: Path, name: str, workdir: Path) -> None:
    pdf = workdir / f"{name}.pdf"
    subprocess.run([sys.executable, str(ROOT / "cv-publish.py"), "--template", template, str(fixture), str(pdf)], check=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", "-singlefile", str(pdf), str(SHOTS / name)], check=True)


def linked_shot(name: str, alt: str) -> str:
    return f"[![{alt}](docs/screenshots/{name}.png)](docs/screenshots/{name}.png)"


def table(*cells: list[str]) -> str:
    header, *body = cells
    rows = [header, [":---:"] * len(header), *body]
    return "".join(f"| {' | '.join(row)} |\n" for row in rows)


def cv_row(names: list[str]) -> str:
    shots = [linked_shot(name, f"{name} template") for name in names]
    credits = ["[Source]({}) · {}".format(*notice_fields(name)) for name in names]
    return table([f"`{name}`" for name in names], shots, credits)


def cv_gallery(names: list[str]) -> str:
    rows = [names[first:first + COLUMNS] for first in range(0, len(names), COLUMNS)]
    return "\n".join(cv_row(row) for row in rows)


def letter_shot_name(letter: Path) -> str:
    return f"letter-{letter.stem}"


def letter_title(letter: Path) -> str:
    return letter.stem.replace("-", " ").capitalize()


def letter_gallery(letters: list[Path]) -> str:
    shots = [linked_shot(letter_shot_name(letter), f"{letter_title(letter)} cover letter") for letter in letters]
    sources = [f"[Markdown]({letter.relative_to(ROOT)})" for letter in letters]
    return table([letter_title(letter) for letter in letters], shots, sources)


def replace_between(text: str, marker: str, content: str) -> str:
    start, end = f"<!-- {marker}:start -->", f"<!-- {marker}:end -->"
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    return f"{head}{start}\n\n{content}\n{end}{tail}"


def main() -> None:
    cv_names = [name for name in available_templates() if name != LETTER_TEMPLATE]
    letters = sorted(LETTERS.glob("*.md"))
    with tempfile.TemporaryDirectory() as workdir:
        for name in cv_names:
            screenshot(name, GALLERY_CV, name, Path(workdir))
        for letter in letters:
            screenshot(LETTER_TEMPLATE, letter, letter_shot_name(letter), Path(workdir))
    readme = replace_between(README.read_text(), "gallery", cv_gallery(cv_names))
    README.write_text(replace_between(readme, "letters", letter_gallery(letters)))


if __name__ == "__main__":
    main()

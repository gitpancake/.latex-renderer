from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

from cv_markdown import parse

REPLACEMENTS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    '"': r"\textquotedbl{}",
}
OPENS_QUOTE_AFTER = " \t\u00a0([{/\u2018\u201c\u2014\u2013'"


def curl_double_quotes(text: str) -> str:
    curled: list[str] = []
    is_open = False
    for index, char in enumerate(text):
        if char != '"':
            curled.append(char)
            continue
        before = text[index - 1] if index else " "
        if is_open:
            curled.append("\u201d")
            is_open = False
        elif before in OPENS_QUOTE_AFTER:
            curled.append("\u201c")
            is_open = True
        elif before.isdigit():
            curled.append(char)
        else:
            curled.append("\u201d")
    return "".join(curled)


def escape(text: str) -> str:
    return "".join(REPLACEMENTS.get(char, char) for char in text)

LINK = re.compile(
    r"(?P<email>[\w.+-]+@[\w-]+(?:\.[\w-]+)+)"
    r"|(?P<url>(?:https?://)?(?:www\.)?(?:[\w-]+\.)+(?:com|dev|io|ai|co|uk|net|org|app|me|xyz|page|ca)\b(?:/[^\s·|,]*)?)",
    re.IGNORECASE,
)
YEAR = re.compile(r"\b\d{4}\b")


def linkify(text: str) -> str:
    pieces: list[str] = []
    cursor = 0
    for match in LINK.finditer(text):
        pieces.append(escape(text[cursor:match.start()]))
        target = match.group()
        if match.group("email"):
            address = f"mailto:{target}"
        elif target.lower().startswith("http"):
            address = target
        else:
            address = f"https://{target}"
        pieces.append(rf"\href{{{escape_url(address)}}}{{{escape(target)}}}")
        cursor = match.end()
    pieces.append(escape(text[cursor:]))
    return "".join(pieces)


def escape_url(address: str) -> str:
    return address.replace("%", r"\%").replace("#", r"\#").replace("_", r"\_").replace("&", r"\&").replace("~", r"\string~")


def role_cells(text: str, bold: int) -> tuple[str, str]:
    left, separator, right = text.partition("·")
    if not separator or not YEAR.search(right):
        left, right = text, ""
    left, right = left.strip(), right.strip()
    lead = text[:bold]
    if lead and left.startswith(lead):
        return rf"\textbf{{{escape(lead)}}}{escape(left[len(lead):])}", escape(right)
    return escape(left), escape(right)


def bold_lead(text: str, bold: int) -> str:
    if not bold:
        return escape(text)
    return rf"\textbf{{{escape(text[:bold])}}}{escape(text[bold:])}"


def emit(line: tuple[str, str, int, bool]) -> str | None:
    text, kind, bold, _ = line
    text = curl_double_quotes(text)
    if kind == "title":
        return rf"\cvname{{{escape(text)}}}"
    if kind == "contact":
        return rf"\cvcontact{{{linkify(text)}}}"
    if kind == "section":
        return rf"\cvsection{{{escape(text)}}}"
    if kind == "role":
        left, right = role_cells(text, bold)
        return rf"\cvrole{{{left}}}{{{right}}}"
    if kind == "descriptor":
        return rf"\cvdescriptor{{{escape(text)}}}"
    if kind == "bullet":
        return rf"\cvbullet{{{bold_lead(text, bold)}}}"
    if kind == "leadin":
        return rf"\cvlead{{{escape(text[:bold])}}}{{{escape(text[bold:])}}}"
    if kind == "pagebreak":
        return r"\cvpagebreak"
    if kind == "body":
        return rf"\cvparagraph{{{escape(text)}}}"
    return None


def document_body(lines: list[tuple[str, str, int, bool]]) -> str:
    return "\n".join(chunk for chunk in map(emit, lines) if chunk) + "\n"


TEMPLATES = Path(__file__).resolve().parent / "templates"
DEFAULT_TEMPLATE = "sb2nov"


def available_templates() -> list[str]:
    return sorted(folder.name for folder in TEMPLATES.iterdir() if (folder / "preamble.tex").exists())


def template_preamble(name: str) -> Path:
    names = available_templates()
    if name not in names:
        raise ValueError(f"unknown template {name!r}. Available: {', '.join(names)}")
    return TEMPLATES / name / "preamble.tex"


Spacing = tuple[float, float]

SPACING_LADDER: tuple[Spacing, ...] = (
    (1.00, 0.0),
    (1.04, 0.5),
    (1.08, 1.0),
    (1.12, 1.5),
    (1.16, 2.0),
    (1.19, 2.5),
    (1.22, 3.0),
    (1.25, 3.5),
)


def spacing_lines(spacing: Spacing) -> str:
    line_spread, paragraph_gap_pt = spacing
    if spacing == SPACING_LADDER[0]:
        return ""
    return f"\\linespread{{{line_spread}}}\\selectfont\n\\addtolength{{\\parskip}}{{{paragraph_gap_pt}pt}}\n"


def loosest_spacing_for(pages: int, compile_at: Callable[[Spacing], int]) -> Spacing:
    if compile_at(SPACING_LADDER[0]) != pages:
        return SPACING_LADDER[0]
    fitting, tighter_than = 0, len(SPACING_LADDER)
    while fitting + 1 < tighter_than:
        middle = (fitting + tighter_than) // 2
        if compile_at(SPACING_LADDER[middle]) == pages:
            fitting = middle
        else:
            tighter_than = middle
    return SPACING_LADDER[fitting]


def render_tex(markdown: str, template: str = DEFAULT_TEMPLATE, spacing: Spacing = SPACING_LADDER[0]) -> str:
    preamble = template_preamble(template).read_text()
    return preamble + "\n" + spacing_lines(spacing) + document_body(parse(markdown)) + "\\end{document}\n"

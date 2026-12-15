# .latex-renderer

Markdown CV in, typeset PDF out. `cv-publish.py` turns a small markdown subset into LaTeX and compiles it with [Tectonic](https://tectonic-typesetting.github.io/), so a CV is plain text you can diff, and the look lives in one preamble file.

![Rendered sample CV](docs/sample-cv.png)

The image is `tests/fixtures/sample-cv.md`, a made-up CV.

## Install

```sh
brew install tectonic
brew install poppler   # provides pdfinfo, used to count pages
git clone https://github.com/gitpancake/.latex-renderer ~/.latex-renderer
```

Python 3.9 or newer. There is nothing to `pip install`.

## Usage

```sh
~/.latex-renderer/cv-publish.py cv.md cv.pdf
# cv.pdf — 1 page(s)
```

`--pages N` exits 1 if the PDF has a different page count. Use it to hold a CV to one page:

```sh
~/.latex-renderer/cv-publish.py cv.md cv.pdf --pages 1
# cv.pdf — 1 page(s)
```

`--watch` re-renders each time you save the markdown, and opens the PDF the first time:

```sh
~/.latex-renderer/cv-publish.py --watch cv.md cv.pdf
# 17:42:08  1 page(s)  1.9s
```

`--pages` and `--watch` cannot be combined.

Everything after a `# Cover letters` heading is dropped, so one file can hold a CV and its letters, and the PDF is the CV alone.

## Markdown subset

```markdown
# Jane Example

jane@example.com · janeexample.dev · London

## Experience

**Staff Engineer** — Acme Widgets, London · 2020 – Present
Platform and payments
- **Cut costs:** saved $3M and 30% of cloud spend
- Led a team of 8 to ship ~12 services

**Skills:** Python, Go

***

## Second page
```

| Markdown | Becomes |
| --- | --- |
| `# Name` | the centred name; the next plain line is the contact line |
| `## Heading` | a section heading with a rule |
| `**Role** — Place · Dates` | a role line, text on the left, the part after the first `·` on the right |
| plain line under a role | an italic descriptor |
| `- item`, `- **Lead:** item` | a bullet, with an optional bold lead |
| `**Lead:** text` | a bold lead line |
| `***` | a page break |

## Change the design

The whole look is `template/preamble.tex`. Edit a macro and re-render. The macros:

| Macro | Used for |
| --- | --- |
| `\cvname{}` | the name at the top |
| `\cvcontact{}` | the contact line |
| `\cvsection{}` | a section heading and its rule |
| `\cvrole{}{}` | a role line: left text, right text |
| `\cvdescriptor{}` | the italic line under a role |
| `\cvbullet{}` | a bullet |
| `\cvlead{}{}` | a bold lead and its text |
| `\cvparagraph{}` | a plain paragraph |
| `\cvpagebreak` | a page break |

Page size, margins, font and heading style are set at the top of the same file.

## Tests

```sh
python3 -m unittest discover tests
```

The compile tests skip themselves when `tectonic` or `pdfinfo` is missing.

## Keeping a real CV out of this repo

`.gitignore` blocks `/applications/`, `cv.md`, `cv-master.md`, `cover-letter.md` and `*.pdf`. A test fails if `git ls-files` lists any PDF, or any markdown outside `tests/fixtures/` other than `README.md` and `CLAUDE.md`. Keep your own CVs in a folder outside the clone.

## Credits

The preamble is adapted from [sb2nov/resume](https://github.com/sb2nov/resume) by Sourabh Bajaj, MIT licensed, ported to Tectonic (XeTeX).

## License

MIT. See `LICENSE`.

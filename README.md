<p align="center">
  <img src="docs/banner.svg" alt=".latex-renderer: markdown CV in, typeset PDF out" width="100%">
</p>

<p align="center">
  <a href="https://github.com/gitpancake/.latex-renderer/actions/workflows/tests.yml"><img src="https://github.com/gitpancake/.latex-renderer/actions/workflows/tests.yml/badge.svg?branch=main" alt="tests"></a>
  <a href="https://github.com/gitpancake/.latex-renderer/tags"><img src="https://img.shields.io/github/v/tag/gitpancake/.latex-renderer?sort=semver&label=version" alt="version"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-blue" alt="Python 3.9+">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/gitpancake/.latex-renderer" alt="MIT licence"></a>
</p>

Write your CV and cover letter in markdown. Get typeset PDFs.

`cv-publish.py` turns a small markdown subset into LaTeX and compiles it with [Tectonic](https://tectonic-typesetting.github.io/). Your CV stays plain text you can diff and keep in git. The look lives in one file per template, so you can change the design without touching the words.

- **No LaTeX to write.** You write markdown. The LaTeX is generated.
- **Six CV designs and a matching cover letter.** All single column, so applicant tracking systems read them safely.
- **Nothing to `pip install`.** Three small Python files and the standard library.
- **Live preview.** `--watch` re-renders each time you save.
- **A page limit you can enforce.** `--pages 1` fails if the CV runs over or comes up short.

**Contents:** [Quick start](#quick-start) · [Usage](#usage) · [Writing your CV](#writing-your-cv) · [Writing a cover letter](#writing-a-cover-letter) · [Templates](#templates) · [How it works](#how-it-works) · [Extending it](#extending-it) · [Forking it](#forking-it) · [Tests](#tests)

## Quick start

You need Python 3.9 or newer, `tectonic`, and `pdfinfo` (part of poppler).

```sh
brew install tectonic poppler
git clone https://github.com/gitpancake/.latex-renderer ~/.latex-renderer
```

On Linux, install Tectonic from [its site](https://tectonic-typesetting.github.io/) and poppler from your package manager.

Render the sample CV to check everything works:

```sh
~/.latex-renderer/cv-publish.py ~/.latex-renderer/tests/fixtures/gallery-cv.md sample.pdf
# sample.pdf — 1 page(s)
```

The first run is slow because Tectonic downloads the LaTeX packages it needs. After that a render takes a second or two.

Then copy the sample, replace the words with your own, and render that:

```sh
cp ~/.latex-renderer/tests/fixtures/gallery-cv.md ~/cv.md
~/.latex-renderer/cv-publish.py ~/cv.md ~/cv.pdf
```

Keep your own CV outside the clone. See [Forking it](#forking-it) for why.

## Usage

```
cv-publish.py <cv.md> <out.pdf> [--template NAME] [--pages N]
cv-publish.py --watch [--template NAME] <cv.md> <out.pdf>
```

| Option | What it does |
| --- | --- |
| `--template NAME` | Picks a design. The default is `sb2nov`. See [Templates](#templates). |
| `--pages N` | Exits 1 if the PDF does not have exactly `N` pages. The PDF is still written, and spacing is never changed. |
| `--watch` | Re-renders each time you save the markdown, and opens the PDF the first time. Stop it with Ctrl-C. |

`--pages` works with `--watch`: each save is re-rendered, and a page mismatch is reported without stopping the watcher.

```sh
~/.latex-renderer/cv-publish.py cv.md cv.pdf --pages 1
# cv.pdf — 1 page(s)

~/.latex-renderer/cv-publish.py --watch cv.md cv.pdf
# 17:42:08  1 page(s)  1.9s
```

**CV and letters in one file.** Everything after a `# Cover letters` heading is dropped, so the PDF is the CV alone. To render a letter, give it its own file. See [Writing a cover letter](#writing-a-cover-letter).

## Writing your CV

The renderer reads a small, fixed subset of markdown. Each line becomes one thing on the page.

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

| You write | You get |
| --- | --- |
| `# Name` | The name at the top. |
| the plain line after the name | The contact line. Emails and web addresses become links. |
| `## Heading` | A section heading. |
| `**Role** — Place · 2020 – Present` | A role line. If the part after the first `·` holds a year, it sits on the right. |
| a plain line right under a role | An italic descriptor. |
| `- item` | A bullet. |
| `- **Lead:** item` | A bullet with a bold lead. |
| `**Lead:** text` | A line with a bold lead. |
| any other plain line | A paragraph. |
| `***` | A page break. |

Things to know:

- A line that starts with bold is a role line if it contains `—` or `·`. Otherwise it is a lead line.
- Bold only works at the start of a line or bullet. Italics, `[text](url)` links, tables and nested lists are not part of the subset.
- Straight double quotes become curly quotes. Characters LaTeX treats as special, such as `&`, `%`, `$` and `_`, are escaped for you.
- Blank lines and `---` are ignored.

For a full example, read [`tests/fixtures/gallery-cv.md`](tests/fixtures/gallery-cv.md). It is a made-up CV, and it is the one in the screenshots below.

## Writing a cover letter

A letter uses the same markdown. Render it with `--template letter`, which has the same letterhead as the default CV design, so the two look like a pair:

```sh
~/.latex-renderer/cv-publish.py --template letter --pages 1 cover-letter.md cover-letter.pdf
```

```markdown
# Jane Example

London · jane@example.com · janeexample.dev

16 December 2026

## Staff Engineer, Payments

Dear Hiring Team,

I am applying for the Staff Engineer role on the Payments team. I specialise in...

Yours sincerely,

Jane Example
```

The `## ` line prints as the subject line. Put a blank line between paragraphs. About 500 words fit on one page, and `--pages 1` fails if you go over.

Three examples, all made up:

<!-- letters:start -->

| Product engineer | Short | Staff engineer |
| :---: | :---: | :---: |
| [![Product engineer cover letter](docs/screenshots/letter-product-engineer.png)](docs/screenshots/letter-product-engineer.png) | [![Short cover letter](docs/screenshots/letter-short.png)](docs/screenshots/letter-short.png) | [![Staff engineer cover letter](docs/screenshots/letter-staff-engineer.png)](docs/screenshots/letter-staff-engineer.png) |
| [Markdown](tests/fixtures/letters/product-engineer.md) | [Markdown](tests/fixtures/letters/short.md) | [Markdown](tests/fixtures/letters/staff-engineer.md) |

<!-- letters:end -->

What the examples have in common:

- **The first paragraph names the role and what you specialise in.** A reader who stops there still knows why you applied.
- **Numbers come with both ends.** "From eleven clicks to two" says more than "80% faster".
- **The posting is quoted, then answered.** Each quote sits next to work that matches it.
- **Each piece of past work names the employer.**

## Templates

Pick a design with `--template <name>`:

```sh
~/.latex-renderer/cv-publish.py --template jake cv.md cv.pdf
```

Click a screenshot to see it full size. Every one is the same markdown file. The seventh template, `letter`, is for [cover letters](#writing-a-cover-letter).

<!-- gallery:start -->

| `billryan` | `jake` | `latexcv-classic` |
| :---: | :---: | :---: |
| [![billryan template](docs/screenshots/billryan.png)](docs/screenshots/billryan.png) | [![jake template](docs/screenshots/jake.png)](docs/screenshots/jake.png) | [![latexcv-classic template](docs/screenshots/latexcv-classic.png)](docs/screenshots/latexcv-classic.png) |
| [Source](https://github.com/billryan/resume) · MIT | [Source](https://github.com/jakegut/resume) · MIT | [Source](https://github.com/jankapunkt/latexcv) · MIT |

| `mcdowell` | `sb2nov` | `simple` |
| :---: | :---: | :---: |
| [![mcdowell template](docs/screenshots/mcdowell.png)](docs/screenshots/mcdowell.png) | [![sb2nov template](docs/screenshots/sb2nov.png)](docs/screenshots/sb2nov.png) | [![simple template](docs/screenshots/simple.png)](docs/screenshots/simple.png) |
| [Source](https://github.com/dnl-blkv/mcdowell-cv) · MIT | [Source](https://github.com/sb2nov/resume) · MIT | [Source](https://github.com/zachscrivena/simple-resume-cv) · Unlicense |

<!-- gallery:end -->

Each CV template ports the look of an open-source CV to this renderer, and `letter` borrows the `sb2nov` letterhead. No source files are copied. The source commit and the full licence text are in `templates/<name>/NOTICE`.

## How it works

```mermaid
flowchart LR
    md[cv.md] --> parse["cv_markdown.py<br/>label each line"]
    parse --> emit["cv_latex.py<br/>one macro call per line"]
    pre["templates/NAME/preamble.tex<br/>defines the macros"] --> emit
    emit --> tex[cv.tex]
    tex --> tectonic[Tectonic]
    tectonic --> pdf[cv.pdf]
```

1. `cv_markdown.py` reads the markdown and labels each line with a kind: `title`, `contact`, `section`, `role`, `descriptor`, `bullet`, `leadin`, `body` or `pagebreak`.
2. `cv_latex.py` escapes the text and writes one macro call per line. A `role` line becomes `\cvrole{...}{...}`, a bullet becomes `\cvbullet{...}`.
3. The template's `preamble.tex` goes on top. It defines what each macro looks like.
4. `cv-publish.py` hands the result to Tectonic in a temporary folder, copies the PDF out, and counts its pages with `pdfinfo`.

The Python decides what each line *is*. The preamble decides how it *looks*. That split is why every template can share one parser.

| File | Job |
| --- | --- |
| `cv-publish.py` | The command line: arguments, compile, page count, `--watch`. |
| `cv_markdown.py` | Markdown to labelled lines. |
| `cv_latex.py` | Labelled lines to LaTeX. Escaping, links, curly quotes. |
| `cv_watch.py` | Decides whether the file changed. |
| `templates/<name>/preamble.tex` | One design. |
| `templates/<name>/NOTICE` | Where the design came from, and its licence. |
| `make-screenshots.py` | Rebuilds the screenshots and the gallery above. |
| `tests/` | Unit tests, compile tests, and the made-up CVs they render. |

## Extending it

### Change a design

Open `templates/<name>/preamble.tex`. Page size, margins and fonts are set at the top. Below them are the macros. Edit one and re-render. `--watch` makes this quick.

| Macro | Used for |
| --- | --- |
| `\cvname{}` | the name at the top |
| `\cvcontact{}` | the contact line |
| `\cvsection{}` | a section heading |
| `\cvrole{}{}` | a role line: left text, right text |
| `\cvdescriptor{}` | the italic line under a role |
| `\cvbullet{}` | a bullet |
| `\cvlead{}{}` | a bold lead and its text |
| `\cvparagraph{}` | a plain paragraph |
| `\cvpagebreak` | a page break |

### Add a template

1. Copy a folder: `cp -r templates/sb2nov templates/mine`.
2. Edit `templates/mine/preamble.tex`. It must define all nine macros above and end with `\begin{document}`.
3. Write `templates/mine/NOTICE`. It needs a `Source:` line with a GitHub URL, a `Source commit:` line, a `Licence:` line, and the licence text of the design you ported.
4. Add the name to `CV_TEMPLATES` in `tests/test_templates.py`.
5. Run the tests. They render the sample CV under your template and check it fits one page.
6. Run `./make-screenshots.py` to add it to the gallery. This needs `pdftoppm`, which comes with poppler.

Any folder in `templates/` that holds a `preamble.tex` is a template. There is no list to register it in.

### Add a markdown rule

A new kind of line touches three places:

1. `parse` in `cv_markdown.py`: recognise the line and give it a new kind.
2. `emit` in `cv_latex.py`: turn that kind into a macro call.
3. Every `preamble.tex`: define the macro.

Add a test to `tests/test_cv_latex.py` first.

## Forking it

Fork it and make it yours. One rule matters: **do not commit a real CV.** This repo is public, and a CV holds your address, phone number and work history.

Two guards help:

- `.gitignore` blocks `/applications/`, `cv.md`, `cv-master.md`, `cover-letter.md` and `*.pdf`.
- A test fails if git tracks any PDF, or any markdown file outside `tests/fixtures/` other than `README.md` and `CLAUDE.md`.

The simplest setup is to keep your CVs in a different folder, or a private repo, and call the renderer by its path.

## Tests

```sh
python3 -m unittest discover tests
```

The compile tests skip themselves when `tectonic`, `pdfinfo` or `pdftotext` is missing. The same command runs on every push and pull request, in `.github/workflows/tests.yml`.

Pull requests are welcome. Keep the fixtures made up: the name in them is `Jane Example`.

## Credits

Each template is adapted from an open-source project and ported to Tectonic (XeTeX). The gallery links to each source, and `templates/<name>/NOTICE` holds the full licence texts.

## Licence

MIT. See [`LICENSE`](LICENSE).

# CLAUDE.md

Markdown CV → LaTeX → PDF through Tectonic. Public, MIT. Called by path: `~/.latex-renderer/cv-publish.py <variant.md> <out.pdf>`.

- Files: `cv-publish.py` (CLI), `cv_markdown.py` (parse), `cv_latex.py` (emit TeX), `cv_watch.py` (change detection), `templates/<name>/preamble.tex` (one look each, chosen with `--template`; every folder needs a `NOTICE`; `make-screenshots.py` rebuilds the README gallery).
- Needs `tectonic` and `pdfinfo` (poppler) on PATH.
- Never commit a real CV, PDF or screenshot of one. Fixtures are `tests/fixtures/*.md` and use `Jane Example`. `tests/test_tracked_files.py` enforces it.
- The README opens with `docs/banner.svg`. Its CV gallery (`gallery:start`/`gallery:end`) and letter gallery (`letters:start`/`letters:end`) are written by `make-screenshots.py` from `tests/fixtures/gallery-cv.md` and `tests/fixtures/letters/*.md`: never edit them by hand.
- `letter` is the cover-letter template. Its letterhead matches `sb2nov`, so a change to one name or contact macro goes in both.
- CI is `.github/workflows/tests.yml` (macOS runner, `brew install tectonic poppler`). The README version badge reads the newest git tag.
- Run tests: `python3 -m unittest discover tests`.

# CLAUDE.md

Markdown CV → LaTeX → PDF through Tectonic. Public, MIT. Called by path: `~/.latex-renderer/cv-publish.py <variant.md> <out.pdf>`.

- Files: `cv-publish.py` (CLI), `cv_markdown.py` (parse), `cv_latex.py` (emit TeX), `cv_watch.py` (change detection), `template/preamble.tex` (the look).
- Needs `tectonic` and `pdfinfo` (poppler) on PATH.
- Never commit a real CV, PDF or screenshot of one. Fixtures are `tests/fixtures/sample-*.md` and use `Jane Example`. `tests/test_tracked_files.py` enforces it.
- The README screenshot is `docs/sample-cv.png`, rendered from `tests/fixtures/sample-cv.md`.
- Run tests: `python3 -m unittest discover tests`.

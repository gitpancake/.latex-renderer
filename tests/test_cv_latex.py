import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cv_latex import SPACING_LADDER, curl_double_quotes, document_body, escape, loosest_spacing_for, render_tex, spacing_lines, template_preamble
from cv_markdown import parse, without_cover_letters

SCRIPTS = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
HAS_TECTONIC = shutil.which("tectonic") and shutil.which("pdfinfo") and shutil.which("pdftotext")


def body(markdown):
    return document_body(parse(markdown))


class EscapeTests(unittest.TestCase):
    def test_every_special_character_is_neutralised(self):
        self.assertEqual(escape("a & b"), r"a \& b")
        self.assertEqual(escape("30%"), r"30\%")
        self.assertEqual(escape("$3M"), r"\$3M")
        self.assertEqual(escape("#1"), r"\#1")
        self.assertEqual(escape("a_b"), r"a\_b")
        self.assertEqual(escape("{x}"), r"\{x\}")
        self.assertEqual(escape("~"), r"\textasciitilde{}")
        self.assertEqual(escape("^"), r"\textasciicircum{}")
        self.assertEqual(escape("\\"), r"\textbackslash{}")

    def test_replacements_are_not_re_escaped(self):
        self.assertEqual(escape("\\{"), r"\textbackslash{}\{")


class QuoteTests(unittest.TestCase):
    def test_a_quoted_phrase_gets_an_opening_and_a_closing_mark(self):
        self.assertEqual(curl_double_quotes('say "hello" now'), "say \u201chello\u201d now")

    def test_a_quote_ending_in_a_digit_still_closes(self):
        self.assertTrue(curl_double_quotes('"30,000+ tasks and 12"').endswith("\u201d"))

    def test_a_quote_after_a_digit_with_none_open_is_an_inch_mark(self):
        self.assertEqual(curl_double_quotes('a 27" screen'), 'a 27" screen')

    def test_curly_quotes_come_back_unchanged(self):
        self.assertEqual(curl_double_quotes("\u201chi\u201d"), "\u201chi\u201d")

    def test_apostrophes_are_unchanged(self):
        self.assertEqual(curl_double_quotes("the agent's job"), "the agent's job")

    def test_a_quote_opens_after_a_bracket_or_dash(self):
        self.assertEqual(curl_double_quotes('("a")\u2014"b"'), "(\u201ca\u201d)\u2014\u201cb\u201d")

    def test_a_quote_opens_after_an_opening_quote_or_brace(self):
        self.assertEqual(curl_double_quotes("'\"a\"' {\"b\"} \u2018\"c\""), "'\u201ca\u201d' {\u201cb\u201d} \u2018\u201cc\u201d")

    def test_a_straight_mark_is_escaped_to_print_straight(self):
        self.assertEqual(escape('27"'), r"27\textquotedbl{}")

    def test_quotes_convert_in_every_line_kind(self):
        for markdown in (
            '# Jane\n\nHe said "hi" there.',
            '# Jane\n\n## Work\n\n- did "x" well',
            '# Jane\n\n## Work\n\n**Eng** — A "Lead" · 2020',
            '# Jane\n\n## Work\n\n**Eng** — A · 2020\nBuilt "x" things',
            '# Jane\n\n## Work\n\n**Lead:** said "x" here',
        ):
            with self.subTest(markdown=markdown):
                tex = body(markdown)
                self.assertNotIn('"', tex)
                self.assertIn("\u201c", tex)
                self.assertIn("\u201d", tex)

    def test_a_quote_spanning_the_end_of_a_bold_lead_keeps_the_bold_span(self):
        tex = body('# Jane\n\n## Work\n\n- **Said "a** b" end')
        self.assertIn("\\textbf{Said \u201ca}", tex)
        self.assertIn(" b\u201d end", tex)


class LineKindTests(unittest.TestCase):
    def test_title_contact_section(self):
        out = body("# Jane Doe\n\njane@example.com · janedoe.dev\n\n## Experience\n")
        self.assertIn(r"\cvname{Jane Doe}", out)
        self.assertIn(r"\cvcontact{\href{mailto:jane@example.com}{jane@example.com} · \href{https://janedoe.dev}{janedoe.dev}}", out)
        self.assertIn(r"\cvsection{Experience}", out)

    def test_role_with_dates_splits_right(self):
        out = body("# N\n\n## E\n\n**Engineer** — Acme, Leeds · 2020 – 2023\n")
        self.assertIn(r"\cvrole{\textbf{Engineer} — Acme, Leeds}{2020 – 2023}", out)

    def test_role_without_year_is_one_left_line(self):
        out = body("# N\n\n## E\n\n**Earlier** — A · B · C\n")
        self.assertIn(r"\cvrole{\textbf{Earlier} — A · B · C}{}", out)

    def test_education_role_without_city(self):
        out = body("# N\n\n## E\n\n**MSc Computer Science** — University of Leeds · 2018 – 2019\n")
        self.assertIn(r"\cvrole{\textbf{MSc Computer Science} — University of Leeds}{2018 – 2019}", out)

    def test_descriptor_bullet_lead_pagebreak(self):
        out = body("# N\n\n## E\n\n**Eng** — A · 2020\nBuilt things\n- did $3M\n- **Bold:** rest\n**Skills:** go\n***\n")
        self.assertIn(r"\cvdescriptor{Built things}", out)
        self.assertIn(r"\cvbullet{did \$3M}", out)
        self.assertIn(r"\cvbullet{\textbf{Bold:} rest}", out)
        self.assertIn(r"\cvlead{Skills:}{ go}", out)
        self.assertIn(r"\cvpagebreak", out)

    def test_letter_paragraphs(self):
        out = body("# Jane\n\ncontact line\n\nDear X,\n\nSecond.\n")
        self.assertEqual(out.count(r"\cvparagraph"), 2)


class LinkTests(unittest.TestCase):
    def test_fixture_contact_line_links_email_and_website(self):
        tex = render_tex((FIXTURES / "sample-cv.md").read_text())
        self.assertIn(r"\href{mailto:jane@example.com}", tex)
        self.assertIn(r"\href{https://janeexample.dev}", tex)


class ContactLinkTests(unittest.TestCase):
    def test_dotted_tech_names_are_not_links(self):
        out = body("# N\n\nRemote · Node.js · example.com/~jane\n")
        self.assertNotIn("href{https://Node.js}", out)
        self.assertIn(r"\href{https://example.com/\string~jane}", out)


class LetterStrippingTests(unittest.TestCase):
    def test_a_bullet_mentioning_the_phrase_is_kept(self):
        self.assertIn("tail", without_cover_letters("- Wrote # Cover letters tooling\n- tail\n"))

    def test_cover_letters_are_dropped(self):
        text = (FIXTURES / "sample-cv.md").read_text()
        self.assertNotIn("Hiring Team", without_cover_letters(text))
        self.assertIn("Skills", without_cover_letters(text))


class SpacingSearchTests(unittest.TestCase):
    def search(self, pages, fits_up_to):
        calls = []

        def compile_at(spacing):
            calls.append(spacing)
            return pages if SPACING_LADDER.index(spacing) <= fits_up_to else pages + 1

        return loosest_spacing_for(pages, compile_at), calls

    def test_picks_the_last_level_that_still_gives_the_page_count(self):
        for fits_up_to in range(len(SPACING_LADDER)):
            with self.subTest(fits_up_to=fits_up_to):
                chosen, calls = self.search(2, fits_up_to)
                self.assertEqual(chosen, SPACING_LADDER[fits_up_to])
                self.assertLessEqual(len(calls), 4)

    def test_returns_level_zero_when_level_zero_misses_the_page_count(self):
        chosen, calls = self.search(2, -1)
        self.assertEqual(chosen, SPACING_LADDER[0])
        self.assertEqual(len(calls), 1)

    def test_level_zero_adds_no_tex_and_the_top_level_stays_below_1_25(self):
        self.assertEqual(spacing_lines(SPACING_LADDER[0]), "")
        self.assertLessEqual(max(spread for spread, _ in SPACING_LADDER), 1.25)

    def test_render_without_spacing_is_unchanged(self):
        expected = template_preamble("sb2nov").read_text() + "\n" + body("# Jane\n") + "\\end{document}\n"
        self.assertEqual(render_tex("# Jane\n"), expected)
        self.assertEqual(render_tex("# Jane\n", spacing=SPACING_LADDER[0]), expected)


@unittest.skipUnless(HAS_TECTONIC, "tectonic, pdfinfo and pdftotext required")
class CompileTests(unittest.TestCase):
    def publish(self, fixture, *extra):
        out = Path(tempfile.mkdtemp()) / "out.pdf"
        done = subprocess.run(
            [sys.executable, str(SCRIPTS / "cv-publish.py"), str(FIXTURES / fixture), str(out), *extra],
            capture_output=True, text=True,
        )
        return done, out

    def text_of(self, pdf):
        return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout

    def test_cv_compiles_to_one_page_with_text_in_order(self):
        done, out = self.publish("sample-cv.md", "--pages", "1")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("— 1 page(s)", done.stdout)
        text = self.text_of(out)
        self.assertNotIn("Hiring Team", text)
        for literal in ("$3M", "30%", "·", "–", "—", "~12"):
            self.assertIn(literal, text)
        positions = [text.index(word) for word in ("Jane Example", "Experience", "Staff Engineer", "Education", "Skills")]
        self.assertEqual(positions, sorted(positions))

    def test_pages_that_level_zero_misses_exits_1_and_still_writes_the_pdf(self):
        done, out = self.publish("sample-cv.md", "--pages", "2")
        self.assertEqual(done.returncode, 1)
        self.assertIn("— 1 page(s)", done.stdout)
        self.assertTrue(out.exists())

    def test_watch_with_pages_renders_instead_of_rejecting_the_flags(self):
        stubs = Path(tempfile.mkdtemp())
        for opener in ("open", "xdg-open"):
            (stubs / opener).write_text("#!/bin/sh\n")
            (stubs / opener).chmod(0o755)
        out = Path(tempfile.mkdtemp()) / "out.pdf"
        watcher = subprocess.Popen(
            [sys.executable, str(SCRIPTS / "cv-publish.py"), "--watch", "--pages", "1", str(FIXTURES / "sample-cv.md"), str(out)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            env={**os.environ, "PATH": f"{stubs}:{os.environ['PATH']}"},
        )
        try:
            line = watcher.stdout.readline()
        finally:
            watcher.kill()
            watcher.wait()
        self.assertIn("1 page(s)", line)

    def test_watch_with_pages_flags_a_page_count_that_misses_the_target(self):
        stubs = Path(tempfile.mkdtemp())
        for opener in ("open", "xdg-open"):
            (stubs / opener).write_text("#!/bin/sh\n")
            (stubs / opener).chmod(0o755)
        out = Path(tempfile.mkdtemp()) / "out.pdf"
        watcher = subprocess.Popen(
            [sys.executable, str(SCRIPTS / "cv-publish.py"), "--watch", "--pages", "2", str(FIXTURES / "sample-cv.md"), str(out)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            env={**os.environ, "PATH": f"{stubs}:{os.environ['PATH']}"},
        )
        try:
            line = watcher.stdout.readline()
        finally:
            watcher.kill()
            watcher.wait()
        self.assertIn("(expected 2)", line)

    def line_of(self, text, needle):
        return next(line for line in text.splitlines() if needle in line)

    def test_roles_use_the_full_line_width(self):
        done, out = self.publish("sample-cv.md")
        self.assertEqual(done.returncode, 0, done.stderr)
        text = self.text_of(out)
        self.assertIn("Apr 2024", self.line_of(text, "Contractor"))
        self.assertIn("Leeds", self.line_of(text, "Distributed Computing"))
        self.assertIn("2018 – 2019", self.line_of(text, "Distributed Computing"))

    def test_gap_under_a_heading_is_the_same_for_every_first_line(self):
        done, out = self.publish("sample-cv.md")
        self.assertEqual(done.returncode, 0, done.stderr)
        html = subprocess.run(["pdftotext", "-bbox-layout", str(out), "-"], capture_output=True, text=True).stdout
        lines = [
            (float(m.group(2)), float(m.group(3)), " ".join(re.findall(r">([^<]+)</word>", m.group(4))))
            for m in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">(.*?)</line>', html, re.S)
        ]
        gaps = {}
        for (_, heading_bottom, heading), (next_top, _, _) in zip(lines, lines[1:]):
            if heading in ("Experience", "Talks", "Languages"):
                gaps[heading] = next_top - heading_bottom
        self.assertEqual(set(gaps), {"Experience", "Talks", "Languages"})
        self.assertLess(max(gaps.values()) - min(gaps.values()), 0.5, gaps)

    def test_page_mismatch_exits_1_and_keeps_pdf(self):
        done, out = self.publish("sample-cv.md", "--pages", "2")
        self.assertEqual(done.returncode, 1)
        self.assertTrue(out.exists())

    def test_letter_renders(self):
        done, out = self.publish("sample-letter.md")
        self.assertEqual(done.returncode, 0, done.stderr)
        text = self.text_of(out)
        self.assertIn("Second paragraph", text)
        self.assertIn("\u201ca quoted phrase\u201d", text)

    def test_an_inch_mark_prints_straight(self):
        done, out = self.publish("sample-cv.md")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('27"', self.text_of(out))


if __name__ == "__main__":
    unittest.main()

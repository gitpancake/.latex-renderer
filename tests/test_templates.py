import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cv_latex import available_templates, template_preamble

FIXTURE = ROOT / "tests" / "fixtures" / "sample-cv.md"
GALLERY_FIXTURE = ROOT / "tests" / "fixtures" / "gallery-cv.md"
LETTER_FIXTURE = ROOT / "tests" / "fixtures" / "sample-letter.md"
LETTERS = ROOT / "tests" / "fixtures" / "letters"
HAS_TECTONIC = shutil.which("tectonic") and shutil.which("pdfinfo") and shutil.which("pdftotext")
CV_TEMPLATES = ["billryan", "jake", "latexcv-classic", "mcdowell", "sb2nov", "simple"]
EXPECTED = sorted([*CV_TEMPLATES, "letter"])
SOURCE_ORDER = ["Jane Example", "Experience", "Staff Engineer", "Education", "Skills", "Talks", "Languages"]


def pdf_text(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


def publish(*args):
    return subprocess.run([sys.executable, str(ROOT / "cv-publish.py"), *args], capture_output=True, text=True)


class TemplateFolderTests(unittest.TestCase):
    def test_every_expected_template_is_found(self):
        self.assertEqual(available_templates(), EXPECTED)

    def test_every_template_has_a_notice_with_source_commit_and_licence(self):
        for name in available_templates():
            with self.subTest(template=name):
                notice = (template_preamble(name).parent / "NOTICE").read_text()
                self.assertIn("https://github.com/", notice)
                self.assertRegex(notice, r"(?i)commit")
                self.assertRegex(notice, r"(?i)permission|unlicense|public domain")

    def test_a_path_is_not_a_template_name(self):
        with tempfile.TemporaryDirectory() as workdir:
            done = publish("--template", "../templates/jake", str(FIXTURE), str(Path(workdir) / "o.pdf"))
        self.assertEqual(done.returncode, 1)

    def test_unknown_template_exits_1_and_lists_the_available_names(self):
        with tempfile.TemporaryDirectory() as workdir:
            done = publish("--template", "nope", str(FIXTURE), str(Path(workdir) / "o.pdf"))
        self.assertEqual(done.returncode, 1)
        for name in EXPECTED:
            self.assertIn(name, done.stderr)


@unittest.skipUnless(HAS_TECTONIC, "needs tectonic, pdfinfo and pdftotext")
class TemplateRenderTests(unittest.TestCase):
    def test_every_cv_template_renders_the_fixture_in_source_order_on_the_same_page_count(self):
        with tempfile.TemporaryDirectory() as workdir:
            pages = {}
            for name in CV_TEMPLATES:
                with self.subTest(template=name):
                    out = Path(workdir) / f"{name}.pdf"
                    done = publish("--template", name, str(FIXTURE), str(out))
                    self.assertEqual(done.returncode, 0, done.stderr)
                    pages[name] = done.stdout.split("—")[1]
                    text = pdf_text(out).lower()
                    self.assertNotIn("hiring team", text)
                    positions = [text.index(word.lower()) for word in SOURCE_ORDER]
                    self.assertEqual(positions, sorted(positions))
            self.assertEqual(len(set(pages.values())), 1, pages)

    def test_gallery_fixture_fits_one_page_under_every_cv_template(self):
        with tempfile.TemporaryDirectory() as workdir:
            for name in CV_TEMPLATES:
                with self.subTest(template=name):
                    done = publish("--template", name, str(GALLERY_FIXTURE), str(Path(workdir) / f"{name}.pdf"))
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertIn("— 1 page(s)", done.stdout)

    def test_sb2nov_name_is_followed_by_a_4pt_gap(self):
        preamble = template_preamble("sb2nov").read_text()
        cvname = next(line for line in preamble.splitlines() if line.startswith("\\newcommand{\\cvname}"))
        self.assertTrue(cvname.endswith("\\par}\\vspace{4pt}}"), cvname)

    def test_letter_quotes_curl_under_every_template(self):
        with tempfile.TemporaryDirectory() as workdir:
            for name in available_templates():
                with self.subTest(template=name):
                    out = Path(workdir) / f"{name}.pdf"
                    done = publish("--template", name, str(LETTER_FIXTURE), str(out))
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertIn("\u201ca quoted phrase\u201d", pdf_text(out))

    def test_letter_template_sets_a_full_letter_on_one_page_in_order(self):
        with tempfile.TemporaryDirectory() as workdir:
            out = Path(workdir) / "letter.pdf"
            done = publish("--template", "letter", "--pages", "1", str(LETTERS / "staff-engineer.md"), str(out))
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            text = pdf_text(out)
        parts = ["Jane Example", "jane@example.com", "16 December 2026", "Staff Engineer, Payments", "Dear Hiring Team", "Yours sincerely"]
        positions = [text.index(part) for part in parts]
        self.assertEqual(positions, sorted(positions))

    def test_every_example_letter_fits_one_page(self):
        letters = sorted(LETTERS.glob("*.md"))
        self.assertTrue(letters)
        with tempfile.TemporaryDirectory() as workdir:
            for letter in letters:
                with self.subTest(letter=letter.name):
                    done = publish("--template", "letter", "--pages", "1", str(letter), str(Path(workdir) / "o.pdf"))
                    self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_default_template_is_sb2nov(self):
        with tempfile.TemporaryDirectory() as workdir:
            default, explicit = Path(workdir) / "a.pdf", Path(workdir) / "b.pdf"
            self.assertEqual(publish(str(FIXTURE), str(default)).returncode, 0)
            self.assertEqual(publish("--template", "sb2nov", str(FIXTURE), str(explicit)).returncode, 0)
            self.assertIn("Jane Example", pdf_text(default))
            self.assertEqual(pdf_text(default), pdf_text(explicit))


if __name__ == "__main__":
    unittest.main()

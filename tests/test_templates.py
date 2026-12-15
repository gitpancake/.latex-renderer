import re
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
HAS_TECTONIC = shutil.which("tectonic") and shutil.which("pdfinfo") and shutil.which("pdftotext")
EXPECTED = ["billryan", "jake", "latexcv-classic", "mcdowell", "sb2nov", "simple"]
SOURCE_ORDER = ["Jane Example", "Experience", "Staff Engineer", "Education", "Skills", "Talks", "Languages"]


def pdf_text(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


def lowest_text_fraction(pdf):
    html = subprocess.run(["pdftotext", "-f", "1", "-l", "1", "-bbox", str(pdf), "-"], capture_output=True, text=True).stdout
    height = float(re.search(r'<page width="[\d.]+" height="([\d.]+)"', html).group(1))
    return max(float(m) for m in re.findall(r'yMax="([\d.]+)"', html)) / height


def text_line_count(pdf):
    return len([line for line in pdf_text(pdf).splitlines() if line.strip()])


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
    def test_every_template_renders_the_fixture_in_source_order_on_the_same_page_count(self):
        with tempfile.TemporaryDirectory() as workdir:
            pages = {}
            for name in available_templates():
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

    def test_gallery_fixture_fits_one_page_under_every_template(self):
        with tempfile.TemporaryDirectory() as workdir:
            for name in available_templates():
                with self.subTest(template=name):
                    done = publish("--template", name, str(GALLERY_FIXTURE), str(Path(workdir) / f"{name}.pdf"))
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertIn("— 1 page(s)", done.stdout)

    def test_pages_fills_further_down_the_page_without_adding_wraps_under_every_template(self):
        with tempfile.TemporaryDirectory() as workdir:
            for name in available_templates():
                with self.subTest(template=name):
                    plain, fitted = Path(workdir) / f"{name}-plain.pdf", Path(workdir) / f"{name}-fitted.pdf"
                    self.assertEqual(publish("--template", name, str(FIXTURE), str(plain)).returncode, 0)
                    done = publish("--template", name, "--pages", "1", str(FIXTURE), str(fitted))
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertGreater(lowest_text_fraction(fitted), lowest_text_fraction(plain) + 0.1)
                    self.assertEqual(text_line_count(fitted), text_line_count(plain))

    def test_letter_quotes_curl_under_every_template(self):
        with tempfile.TemporaryDirectory() as workdir:
            for name in available_templates():
                with self.subTest(template=name):
                    out = Path(workdir) / f"{name}.pdf"
                    done = publish("--template", name, str(LETTER_FIXTURE), str(out))
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertIn("\u201ca quoted phrase\u201d", pdf_text(out))

    def test_default_template_is_sb2nov(self):
        with tempfile.TemporaryDirectory() as workdir:
            default, explicit = Path(workdir) / "a.pdf", Path(workdir) / "b.pdf"
            self.assertEqual(publish(str(FIXTURE), str(default)).returncode, 0)
            self.assertEqual(publish("--template", "sb2nov", str(FIXTURE), str(explicit)).returncode, 0)
            self.assertIn("Jane Example", pdf_text(default))
            self.assertEqual(pdf_text(default), pdf_text(explicit))


if __name__ == "__main__":
    unittest.main()

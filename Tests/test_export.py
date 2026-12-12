import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

CODE = Path(__file__).resolve().parents[1] / '07_Codigo'
sys.path.insert(0, str(CODE))
import md2pdf
from html_safety import passive_html


class SafeExport(unittest.TestCase):
    def test_passive_html_and_image_boundaries(self):
        output = passive_html('<html><head></head><body><script>fetch("https://example.invalid")</script><img src="https://example.invalid/a" onerror="run()"><a href="javascript:run()">link</a><p>Texto</p></body></html>')
        self.assertNotIn('<script', output)
        self.assertNotIn('onerror', output)
        self.assertNotIn('javascript:', output)
        self.assertNotIn('src="https:', output)
        self.assertIn('Content-Security-Policy', output)
        self.assertIn('Texto', output)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                md2pdf.inline_local_image('../secret.png', Path(folder))
            with self.assertRaises(ValueError):
                md2pdf.inline_local_image('https://example.invalid/a.png', Path(folder))

    def test_html_export_does_not_rewrite_source_or_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'doc.md'
            original = '# Fixture\n\n| A | B |\n| --- | --- |\n| Uno | Dos |\n'
            source.write_text(original, encoding='utf-8')
            target = Path(folder) / 'doc.html'
            theme = next(iter(md2pdf.THEMES))
            md2pdf.convert(source, target, 30, theme, 'continuous')
            self.assertIn('<table', target.read_text(encoding='utf-8'))
            self.assertEqual(source.read_text(encoding='utf-8'), original)
            with self.assertRaises(FileExistsError):
                md2pdf.convert(source, target, 30, theme, 'continuous')
            self.assertEqual(md2pdf.derive_output_path(source, None, 'paged', True).name, 'doc_paged.pdf')

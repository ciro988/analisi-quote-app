import unittest
from scripts.web_archive_bot import extract_html


class ExtractorTests(unittest.TestCase):
    def test_extracts_text_and_resolves_links(self):
        html = """<html><head><title>Test</title><script>ignore()</script></head>
        <body><h1>Partita</h1><p>Risultato 2 - 1</p>
        <a href="/match/123">Dettaglio</a><a href="https://other.example/x">Esterno</a>
        <style>.x{}</style></body></html>"""
        result = extract_html(html, "https://example.test/")
        self.assertIn("Partita", result["text"])
        self.assertIn("Risultato 2 - 1", result["text"])
        self.assertNotIn("ignore()", result["text"])
        self.assertIn("https://example.test/match/123", result["links"])
        self.assertIn("https://other.example/x", result["links"])

    def test_removes_duplicate_links(self):
        html = '<a href="/x">uno</a><a href="/x">due</a>'
        result = extract_html(html, "https://example.test/")
        self.assertEqual(result["links"], ["https://example.test/x"])


if __name__ == "__main__":
    unittest.main()

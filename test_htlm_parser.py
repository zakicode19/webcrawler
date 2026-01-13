import unittest

from crawl import get_h1_from_html, get_first_paragraph_from_html


class TestExtractHtml(unittest.TestCase):
    def test_get_h1(self):
        input_html ="""
            <html>
                <body>
                    <h1>Welcome to Boot.dev</h1>
                    <main>
                    <p>Learn to code by building real projects.</p>
                    <p>This is the second paragraph.</p>
                    </main>
                </body>
            </html>
        """
        actual = get_h1_from_html(input_html)
        expected = "Welcome to Boot.dev"
        self.assertEqual(actual, expected)

    def test_get_h1_from_html_basic(self):
        input_body = '<html><body><h1>Test Title</h1></body></html>'
        actual = get_h1_from_html(input_body)
        expected = "Test Title"
        self.assertEqual(actual, expected)

    def test_get_first_paragraph_from_html_main_priority(self):
        input_body = '''<html><body>
            <p>Outside paragraph.</p>
            <main>
                <p>Main paragraph.</p>
            </main>
        </body></html>'''
        actual = get_first_paragraph_from_html(input_body)
        expected = "Main paragraph."
        self.assertEqual(actual, expected)

   


if __name__ == "__main__":
    unittest.main()

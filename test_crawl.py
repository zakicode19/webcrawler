import unittest

from crawl import normalize_url, get_urls_from_html,get_images_from_html, extract_page_data


class TestCrawl(unittest.TestCase):
    def test_normalize_url_protocol(self):
        input_url = "https://blog.boot.dev/path"
        actual = normalize_url(input_url)
        expected = "blog.boot.dev/path"
        self.assertEqual(actual, expected)

    def test_normalize_url_slash(self):
        input_url = "https://blog.boot.dev/path/"
        actual = normalize_url(input_url)
        expected = "blog.boot.dev/path"
        self.assertEqual(actual, expected)

    def test_normalize_url_capitals(self):
        input_url = "https://BLOG.boot.dev/path"
        actual = normalize_url(input_url)
        expected = "blog.boot.dev/path"
        self.assertEqual(actual, expected)

    def test_normalize_url_http(self):
        input_url = "http://BLOG.boot.dev/path"
        actual = normalize_url(input_url)
        expected = "blog.boot.dev/path"
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_absolute(self):
        input_url = "https://blog.boot.dev"
        input_body = '<html><body><a href="https://blog.boot.dev"><span>Boot.dev</span></a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://blog.boot.dev"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_relative(self):
        input_url = "https://blog.boot.dev"
        input_body = '<html><body><a href="log.html"><span>Boot.dev</span></a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://blog.boot.dev/log.html"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_no_url(self):
        input_url = "https://blog.boot.dev"
        input_body = '<html><body><img src="/logo.png" alt="Logo"><span>Boot.dev</span></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = []
        self.assertEqual(actual, expected)

    def test_get_images_from_html_relative(self):
        input_url = "https://blog.boot.dev"
        input_body = '<html><body><img src="/logo.png" alt="Logo"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        expected = ["https://blog.boot.dev/logo.png"]
        self.assertEqual(actual, expected)
    
    def test_get_images_from_html_absolute(self):
        input_url = "https://blog.boot.dev"
        input_body = '<html><body><img src="https://blog.boot.dev/logo.png" alt="Logo"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        expected = ["https://blog.boot.dev/logo.png"]
        self.assertEqual(actual, expected)

    def test_extract_page_data_basic(self):
        input_url = "https://blog.boot.dev"
        input_body = '''<html><body>
            <h1>Test Title</h1>
            <p>This is the first paragraph.</p>
            <a href="/link1">Link 1</a>
            <img src="/image1.jpg" alt="Image 1">
        </body></html>'''
        actual = extract_page_data(input_body, input_url)
        expected = {
            "url": "https://blog.boot.dev",
            "h1": "Test Title",
            "first_paragraph": "This is the first paragraph.",
            "outgoing_links": ["https://blog.boot.dev/link1"],
            "image_urls": ["https://blog.boot.dev/image1.jpg"]
        }
        self.assertEqual(actual, expected)

    def test_extract_page_data(self):
        input_url = "https://blog.boot.dev"
        input_body = '''<html><body>
            <h1>Test Title</h1>
            
            <p>This is the first paragraph.</p>
            <main> <p>This is the real first paragraph.</p></main>
            <a href="/link1">Link 1</a>
            <img src="/image1.jpg" alt="Image 1">
        </body></html>'''
        actual = extract_page_data(input_body, input_url)
        expected = {
            "url": "https://blog.boot.dev",
            "h1": "Test Title",
            "first_paragraph": "This is the real first paragraph.",
            "outgoing_links": ["https://blog.boot.dev/link1"],
            "image_urls": ["https://blog.boot.dev/image1.jpg"]
        }
        self.assertEqual(actual, expected)


    def test_extract_page_data_no_links(self):
            input_url = "https://blog.boot.dev"
            input_body = '''<html><body>
                <h1>Test Title</h1>
                
                <p>This is the first paragraph.</p>
                <main> <p>This is the real first paragraph.</p></main>
                
                <img src="/image1.jpg" alt="Image 1">
            </body></html>'''
            actual = extract_page_data(input_body, input_url)
            expected = {
                "url": "https://blog.boot.dev",
                "h1": "Test Title",
                "first_paragraph": "This is the real first paragraph.",
                "outgoing_links": [],
                "image_urls": ["https://blog.boot.dev/image1.jpg"]
            }
            self.assertEqual(actual, expected)
    def test_extract_page_data_empty_page(self):
            input_url = "https://blog.boot.dev"
            input_body = '''<html><body>
                <h1>Test Title</h1>
                
            </body></html>'''
            actual = extract_page_data(input_body, input_url)
            expected = {
                "url": "https://blog.boot.dev",
                "h1": "Test Title",
                "first_paragraph": None,
                "outgoing_links": [],
                "image_urls": []
            }
            self.assertEqual(actual, expected)
if __name__ == "__main__":
    unittest.main()

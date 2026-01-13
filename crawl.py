from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
import requests
import asyncio
import aiohttp
import csv

def normalize_url(ulr: str) -> str:
        """
        Normalize a URL by removing the protocol and trailing slashes.
        """
        parsed_url = urlparse(ulr)
        normalized_url = f"{parsed_url.netloc}{parsed_url.path}"
        return normalized_url.rstrip('/').lower()


def get_h1_from_html(html):

    """
    Extract and return the text inside the first <h1> tag from the given HTML string.
    If no <h1> tag is found, return None.
    """
    soup = BeautifulSoup(html, 'html.parser')
    h1_tag = soup.find('h1')
    if h1_tag:
        return h1_tag.get_text(strip=True)
    return None

def get_first_paragraph_from_html(html):
    """
    Extract and return the text inside the first <p> tag from the given HTML string.
    first look for <main> tag, then look for <p> tag inside it.
    If no <main> tag is found, look for <p> tag 
    If no <p> tag is found, return None.
    """
    soup = BeautifulSoup(html, 'html.parser')
    main_tag = soup.find('main')
    if main_tag:
        p_tag = main_tag.find('p')
        if p_tag:
            return p_tag.get_text(strip=True)
    p_tag = soup.find('p')
    if p_tag:
        return p_tag.get_text(strip=True)
    return None

def get_urls_from_html(html, base_url):

    """
    Extract and return a list of  URLs from all <a> tags in the given HTML string.
    Relative URLs should be converted to absolute URLs using the provided base_url.
    """
    soup = BeautifulSoup(html, 'html.parser')
    a_tags = soup.find_all('a')
    urls = []
    for tag in a_tags:
        href = tag.get('href')
        if href:
            try:
                href = urljoin(base_url, href)
                urls.append(href)
            except Exception as e:
                print(f"{str(e)}: {href}")
    return urls

def get_images_from_html(html, base_url):
    """
    Extract and return a list of image URLs from all <img> tags in the given HTML string.
    Relative URLs should be converted to absolute URLs using the provided base_url.
    """
    soup = BeautifulSoup(html, 'html.parser')
    img_tags = soup.find_all('img')
    img_urls = []
    for tag in img_tags:
        src = tag.get('src')
        if src:
            try:
                src = urljoin(base_url, src)
                img_urls.append(src)
            except Exception as e:
                print(f"{str(e)}: {src}")
    return img_urls

def extract_page_data(html, page_url):
    url= page_url
    h1 = get_h1_from_html(html)
    first_paragraph = get_first_paragraph_from_html(html)
    outgoing_links =  get_urls_from_html(html, page_url)
    image_urls =  get_images_from_html(html, page_url)
    page_data = {
        "url": url,
        "h1": h1,
        "first_paragraph": first_paragraph ,
        "outgoing_links":outgoing_links,
        "image_urls": image_urls
    }
    return page_data

def get_html(url):
    try:
        response = requests.get(url, headers={"User-Agent": "BootCrawler/1.0"})
    except Exception as e:
        raise Exception(f"network error while fetching {url}: {e}")

    if response.status_code > 399:
        raise Exception(f"got HTTP error: {response.status_code} {response.reason}")

    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type:
        raise Exception(f"got non-HTML response: {content_type}")

    return response.text


def crawl_page(base_url, current_url=None, page_data=None):
    if page_data is None:
        page_data = {}

    if current_url is None:
        current_url = base_url

    try:
        html = get_html(current_url)
    except Exception as e:
        print(f"Error fetching {current_url}: {e}")
        return page_data
    except KeyboardInterrupt:
        print("Crawling interrupted by user.")
        return page_data

    page_info = extract_page_data(html, current_url)
    normalized_current_url = normalize_url(current_url)
    page_data[normalized_current_url] = page_info
    print(f"Crawled: {current_url}")
    for link in page_info["outgoing_links"]:
        normalized_link = normalize_url(link)
        if normalized_link not in page_data and normalize_url(base_url) in normalized_link:
            crawl_page(base_url, link, page_data)

    return page_data


class AsyncCrawler:
    def __init__(self, base_url, max_concurrency, max_pages):
        self.base_url = base_url
        self.base_domain = urlparse(base_url).netloc
        self.page_data = {}
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.max_pages = max_pages
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self.session = None
        self.should_stop = False
        self.all_tasks = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()

    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if self.should_stop:
                return False
            if normalized_url in self.page_data:
                return False
            if len(self.page_data) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl.")
                for task in self.all_tasks:
                    if not task.done():
                        task.cancel()
                return False
            return True

    async def get_html(self, url):
        try:
            async with self.session.get(url) as response:
                if response.status > 399:
                    print(f"Error: HTTP {response.status} for {url}")
                    return None

                content_type = response.headers.get("content-type", "")
                if "text/html" not in content_type:
                    print(f"Error: Non-HTML content {content_type} for {url}")
                    return None

                return await response.text()
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None

    async def crawl_page(self, current_url):
        if self.should_stop:
            return

        current_url_obj = urlparse(current_url)
        if current_url_obj.netloc != self.base_domain:
            return

        normalized_url = normalize_url(current_url)

        is_new = await self.add_page_visit(normalized_url)
        if not is_new:
            return

        async with self.semaphore:
            print(
                f"Crawling {current_url} (Active: {self.max_concurrency - self.semaphore._value})"
            )
            html = await self.get_html(current_url)
            if html is None:
                return

            page_info = extract_page_data(html, current_url)
            async with self.lock:
                self.page_data[normalized_url] = page_info

            next_urls = get_urls_from_html(html, self.base_url)

        if self.should_stop:
            return

        tasks = []
        for next_url in next_urls:
            task = asyncio.create_task(self.crawl_page(next_url))
            tasks.append(task)
            self.all_tasks.add(task)

        if tasks:
            try:
                await asyncio.gather(*tasks, return_exceptions=True)
            finally:
                for task in tasks:
                    self.all_tasks.discard(task)

    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data


async def crawl_site_async(base_url, max_concurrency, max_pages):
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()


def write_csv_report(page_data, filename="report.csv"):
    with open(filename, 'w', newline='') as csvfile:
        fieldnames = ["page_url", "h1", "first_paragraph", "outgoing_link_urls", "image_urls"]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    
        writer.writeheader()
        for d_ in page_data.values():
            
            writer.writerow({
                "page_url": d_['url'],
                "h1": d_['h1'],
                "first_paragraph": d_['first_paragraph'],
                "outgoing_link_urls": ';'.join(d_['outgoing_links']),
                "image_urls": ';'.join(d_['image_urls']),
            })

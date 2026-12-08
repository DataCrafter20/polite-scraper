import requests
import time
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin

URL = "https://books.toscrape.com/"

BASE_DIR = Path(__file__).resolve().parent.parent
HEADERS = {"User-Agent": "FlyRankInternship-A9/1.0 (https://github.com/DataCrafter20)"}

def get_page(url, cache_file):
    if cache_file.exists():
        html = cache_file.read_bytes()
        print(f"CACHE HIT: {cache_file.name}")

    else:
        time.sleep(0.5)
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_bytes(response.content)

        html = response.content
        print(f"FETCH: {cache_file.name}")

    return html

all_book_urls = []
current_url = URL

catalogue_pages = 0
while current_url and catalogue_pages < 3:
    cache_file = BASE_DIR / "cache" / f"catalogue-page-{catalogue_pages + 1}.html"

    page_html = get_page(current_url, cache_file)
    soup = BeautifulSoup(page_html, "html.parser")

    book_links = soup.select("article.product_pod h3 a")

    for link in book_links:
        book_url = urljoin(current_url, link["href"])

        if book_url not in all_book_urls:
            all_book_urls.append(book_url)

    next_link = soup.select_one("li.next a")
    if next_link:
        current_url = urljoin(current_url, next_link["href"])
    else:
        current_url = None

    catalogue_pages += 1
print(f"catalogue_pages={catalogue_pages}")
print(f"discovered={len(all_book_urls)}")
print(f"unique_urls={len(set(all_book_urls))}")


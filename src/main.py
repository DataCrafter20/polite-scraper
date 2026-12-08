import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field, ValidationError


BASE_URL = "https://books.toscrape.com/"
BASE_DIR = Path(__file__).resolve().parent.parent

CACHE_DIR = BASE_DIR / "cache"
OUTPUT_DIR = BASE_DIR / "output"

HEADERS = {
    "User-Agent": "FlyRankInternship-A9/1.0 (https://github.com/DataCrafter20)"
}

REQUEST_DELAY = 0.5
TIMEOUT = 10


class Book(BaseModel):
    title: str = Field(min_length=1)
    product_url: str
    price_text: str
    price_gbp: float = Field(gt=0)
    availability_text: str
    rating_text: str
    description: Optional[str] = None
    source_page: int = Field(ge=1)
    fetched_at: str


stats = {
    "pages_fetched": 0,
    "cache_hits": 0,
    "failed_pages": 0,
    "invalid_records": 0
}

errors = []


def get_page(url, cache_file):
    if cache_file.exists():
        stats["cache_hits"] = stats["cache_hits"] + 1
        print("CACHE HIT: " + cache_file.name)
        return cache_file.read_bytes()

    for attempt in range(2):
        try:
            time.sleep(REQUEST_DELAY)

            response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            stats["pages_fetched"] = stats["pages_fetched"] + 1

            if response.status_code >= 500 and attempt == 0:
                print("SERVER ERROR: retrying " + url)
                continue

            response.raise_for_status()

            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_bytes(response.content)

            print("FETCH: " + cache_file.name)
            return response.content

        except requests.Timeout:
            if attempt == 0:
                print("TIMEOUT: retrying " + url)
                continue
            raise

    raise requests.RequestException("Page failed after retry")


def discover_books():
    current_url = BASE_URL
    catalogue_pages = 0
    book_sources = {}

    while current_url is not None and catalogue_pages < 3:
        page_number = catalogue_pages + 1
        cache_file = CACHE_DIR / ("catalogue-page-" + str(page_number) + ".html")

        page_html = get_page(current_url, cache_file)
        soup = BeautifulSoup(page_html, "html.parser")

        book_links = soup.select("article.product_pod h3 a")

        for link in book_links:
            book_url = urljoin(current_url, link["href"])

            if book_url not in book_sources:
                book_sources[book_url] = page_number

        next_link = soup.select_one("li.next a")

        if next_link is not None:
            current_url = urljoin(current_url, next_link["href"])
        else:
            current_url = None

        catalogue_pages = catalogue_pages + 1

    print("")
    print("CATALOGUE RESULTS")
    print("catalogue_pages=" + str(catalogue_pages))
    print("discovered=" + str(len(book_sources)))
    print("unique_urls=" + str(len(set(book_sources))))

    return book_sources, catalogue_pages


def extract_book(html, product_url, source_page):
    soup = BeautifulSoup(html, "html.parser")

    product = soup.select_one("div.product_main")

    if product is None:
        raise ValueError("Could not find the book information")

    title_tag = product.select_one("h1")
    price_tag = product.select_one(".price_color")
    availability_tag = product.select_one(".availability")
    rating_tag = product.select_one(".star-rating")
    description_tag = soup.select_one("#product_description + p")

    if title_tag is None:
        raise ValueError("Missing title")
    if price_tag is None:
        raise ValueError("Missing price")
    if availability_tag is None:
        raise ValueError("Missing availability")
    if rating_tag is None:
        raise ValueError("Missing rating")

    title = title_tag.get_text(strip=True)
    price_text = price_tag.get_text(strip=True)

    availability_words = availability_tag.get_text(" ", strip=True).split()
    availability_text = " ".join(availability_words)

    cleaned_price = price_text.replace("£", "")
    cleaned_price = cleaned_price.replace(",", "")
    cleaned_price = cleaned_price.strip()
    price_gbp = float(Decimal(cleaned_price))

    rating_text = None
    rating_classes = rating_tag.get("class", [])
    for item in rating_classes:
        if item != "star-rating":
            rating_text = item

    description = None
    if description_tag is not None:
        description = description_tag.get_text(" ", strip=True)

    book_data = {
        "title": title,
        "product_url": product_url,
        "price_text": price_text,
        "price_gbp": price_gbp,
        "availability_text": availability_text,
        "rating_text": rating_text,
        "description": description,
        "source_page": source_page,
        "fetched_at": datetime.now(timezone.utc).isoformat()
    }

    return book_data


def scrape_books(book_sources):
    valid_books = []
    number = 0
    total = len(book_sources)

    for product_url in book_sources:
        number = number + 1
        source_page = book_sources[product_url]

        url_hash = hashlib.sha1(product_url.encode()).hexdigest()
        cache_file = CACHE_DIR / "books" / ("book-" + url_hash + ".html")

        print("")
        print("Processing book " + str(number) + "/" + str(total))

        try:
            html = get_page(product_url, cache_file)
            book_data = extract_book(html, product_url, source_page)
            book = Book.model_validate(book_data)
            valid_books.append(book.model_dump())

        except ValidationError as error:
            stats["invalid_records"] = stats["invalid_records"] + 1

            errors.append({
                "type": "validation_error",
                "product_url": product_url,
                "reason": str(error)
            })

            print("VALIDATION FAILED: " + product_url)

        except Exception as error:
            stats["failed_pages"] = stats["failed_pages"] + 1

            errors.append({
                "type": "fetch_or_extraction_error",
                "product_url": product_url,
                "reason": str(error)
            })

            print("PAGE FAILED: " + product_url)

    return valid_books


def save_results(valid_books, start_time, catalogue_pages, attempted):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    books_file = OUTPUT_DIR / "books.json"
    books_text = json.dumps(valid_books, indent=4, ensure_ascii=False)
    books_file.write_text(books_text, encoding="utf-8")

    errors_file = OUTPUT_DIR / "errors.json"
    errors_text = json.dumps(errors, indent=4, ensure_ascii=False)
    errors_file.write_text(errors_text, encoding="utf-8")

    finish_time = datetime.now(timezone.utc)
    duration = (finish_time - start_time).total_seconds()

    report = {
        "run_started_at": start_time.isoformat(),
        "run_finished_at": finish_time.isoformat(),
        "duration_seconds": round(duration, 2),
        "catalogue_pages": catalogue_pages,
        "detail_pages_attempted": attempted,
        "pages_fetched": stats["pages_fetched"],
        "cache_hits": stats["cache_hits"],
        "valid_records": len(valid_books),
        "invalid_records": stats["invalid_records"],
        "failed_pages": stats["failed_pages"]
    }

    report_file = OUTPUT_DIR / "run-report.json"
    report_text = json.dumps(report, indent=4)
    report_file.write_text(report_text, encoding="utf-8")

    print("")
    print("SCRAPER REPORT")
    print(report_text)


def main():
    parser = argparse.ArgumentParser(
        description="A polite scraper for Books to Scrape"
    )

    parser.add_argument(
        "--test-broken-page",
        action="store_true",
        help="Test whether the scraper survives one broken page"
    )

    args = parser.parse_args()

    start_time = datetime.now(timezone.utc)

    print("Starting the Books to Scrape project...")

    book_sources, catalogue_pages = discover_books()

    if args.test_broken_page:
        broken_url = (
            "https://books.toscrape.com/catalogue/"
            "this-book-does-not-exist_99999/index.html"
        )
        book_sources[broken_url] = 1
        print("")
        print("BROKEN PAGE TEST ENABLED")

    attempted = len(book_sources)

    valid_books = scrape_books(book_sources)

    save_results(valid_books, start_time, catalogue_pages, attempted)

    print("")
    print("SCRAPING FINISHED")
    print("Valid books saved: " + str(len(valid_books)))
    print("Errors recorded: " + str(len(errors)))


if __name__ == "__main__":
    main()

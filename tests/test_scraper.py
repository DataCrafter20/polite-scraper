import json
import pytest
from pathlib import Path
from pydantic import ValidationError

from src.main import Book

BASE_DIR = Path(__file__).resolve().parent.parent


def load_books():
    books_file = BASE_DIR / "output" / "books.json"
    text = books_file.read_text(encoding="utf-8")
    books = json.loads(text)
    return books


def test_books_json_contains_60_records():
    books = load_books()
    assert len(books) == 60


def test_all_book_urls_are_unique():
    books = load_books()

    urls = []
    for book in books:
        urls.append(book["product_url"])

    unique_urls = set(urls)
    assert len(urls) == len(unique_urls)


def test_book_model_accepts_valid_record():
    book = Book(
        title="Test Book",
        product_url="https://books.toscrape.com/test.html",
        price_text="£10.00",
        price_gbp=10.00,
        availability_text="In stock",
        rating_text="Three",
        description="A test book",
        source_page=1,
        fetched_at="2026-12-08T12:00:00+00:00"
    )

    assert book.title == "Test Book"
    assert book.price_gbp == 10.00


def test_book_model_rejects_invalid_price():
    with pytest.raises(ValidationError):
        Book(
            title="Invalid Book",
            product_url="https://books.toscrape.com/test.html",
            price_text="£0.00",
            price_gbp=0,
            availability_text="In stock",
            rating_text="Three",
            description=None,
            source_page=1,
            fetched_at="2026-12-08T12:00:00+00:00"
        )
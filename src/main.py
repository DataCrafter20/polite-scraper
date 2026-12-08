import requests
from pathlib import Path

URL = "https://books.toscrape.com/"

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_FILE = BASE_DIR / "cache" / "catalogue-page-1.html"

HEADERS = {
    "User-Agent": "FlyRankInternship-A9/1.0 (https://github.com/DataCrafter20)"
}
if CACHE_FILE.exists():
    html = CACHE_FILE.read_bytes()
    print("CACHE HIT")

else:

    response = requests.get(URL, headers=HEADERS, timeout=10)
    response.raise_for_status()
    CACHE_FILE.write_bytes(response.content)

    html = response.content

    print("FETCH")

print(f"Response size: {len(html)} bytes")

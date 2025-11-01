
# ...existing code...
#!/usr/bin/env python3
"""
Simple, polite web scraper.
Usage:
  python Trial.py "https://example.com/list" "article .title" --attr href --out data.csv
Adjust selectors/fields as needed.
"""
import csv
import time
import logging
import argparse
from urllib.parse import urlparse, urljoin
from urllib import robotparser
import requests
from bs4 import BeautifulSoup

# Configuration
HEADERS = {
    "User-Agent": "MyScraper/1.0 (+https://yourdomain.example) - contact: you@example.com"
}
REQUEST_TIMEOUT = 10
MAX_RETRIES = 3
RETRY_BACKOFF = 2  # seconds (exponential backoff)
DELAY_BETWEEN_REQUESTS = 1.0  # polite delay

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def allowed_by_robots(url):
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    rp = robotparser.RobotFileParser()
    rp.set_url(urljoin(base, "/robots.txt"))
    try:
        rp.read()
        return rp.can_fetch(HEADERS["User-Agent"], url)
    except Exception:
        logging.warning("Could not read robots.txt; proceeding with caution.")
        return True


def fetch(url):
    last_exc = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            last_exc = e
            wait = RETRY_BACKOFF ** (attempt - 1)
            logging.warning("Fetch failed (attempt %d/%d): %s — retrying in %ds", attempt, MAX_RETRIES, e, wait)
            time.sleep(wait)
    raise last_exc


def scrape_list_page(url, selector, attr=None):
    if not allowed_by_robots(url):
        raise SystemExit(f"Scraping disallowed by robots.txt: {url}")

    html = fetch(url)
    time.sleep(DELAY_BETWEEN_REQUESTS)
    soup = BeautifulSoup(html, "html.parser")
    items = []
    for el in soup.select(selector):
        if attr:
            val = el.get(attr)
            if val:
                val = urljoin(url, val)
        else:
            val = el.get_text(strip=True)
        items.append(val)
    return items


def save_csv(rows, out_file, header=None):
    with open(out_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if header:
            writer.writerow(header)
        for r in rows:
            writer.writerow([r])


def main():
    parser = argparse.ArgumentParser(description="Simple polite scraper")
    parser.add_argument("url", help="Page URL to scrape")
    parser.add_argument("selector", help="CSS selector for target elements (e.g. 'article .title' )")
    parser.add_argument("--attr", help="If set, extract this attribute instead of text (e.g. href, src)")
    parser.add_argument("--out", default="results.csv", help="Output CSV file")
    args = parser.parse_args()

    logging.info("Scraping %s using selector '%s' (attr=%s)", args.url, args.selector, args.attr)
    data = scrape_list_page(args.url, args.selector, args.attr)
    save_csv(data, args.out, header=["value"])
    logging.info("Saved %d rows to %s", len(data), args.out)


if __name__ == "__main__":
    main()
# ...existing code...
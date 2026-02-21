import time
import feedparser
from bs4 import BeautifulSoup
from datetime import datetime

FEED_URL = "https://status.openai.com/history.rss"


def clean_html(html):
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(" ", strip=True)


def get_status(text):
    if "Status:" in text:
        return text.split("Status:")[1].strip()
    return text


def fetch_status():
    feed = feedparser.parse(FEED_URL)
    results = []

    for entry in feed.entries:

        title = entry.title

        published = datetime(*entry.published_parsed[:6]).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        description = clean_html(entry.summary)
        status = get_status(description)

        results.append((published, title, status))

    return results


def run_tracker():
    print("Monitoring OpenAI status...\n")

    seen = set()

    while True:

        incidents = fetch_status()

        for published, product, status in incidents:

            key = published + product

            if key not in seen:
                seen.add(key)

                print("--------------------------------------------------")
                print(f"[{published}] Product: {product}")
                print(f"Status: {status}")
                print("--------------------------------------------------\n")

        time.sleep(60)


if __name__ == "__main__":
    run_tracker()
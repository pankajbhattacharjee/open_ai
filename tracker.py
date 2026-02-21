import time
import feedparser
import re
from datetime import datetime

FEED_URL = "https://status.openai.com/history.atom"

seen_ids = set()

def clean_text(text):
    text = re.sub('<.*?>', '', text)      # remove HTML
    text = text.replace('\n', ' ')
    text = re.sub('\s+', ' ', text)
    return text.strip()

def fetch_updates():
    feed = feedparser.parse(FEED_URL)

    for entry in feed.entries:
        if entry.id not in seen_ids:
            seen_ids.add(entry.id)

            timestamp = entry.updated
            product = clean_text(entry.title)
            status = clean_text(entry.summary)

            print(f"[{timestamp}] Product: {product}")
            print(f"Status: {status}")
            print()

def main():
    print("Listening for OpenAI status updates...\n")

    while True:
        try:
            fetch_updates()
            time.sleep(60)
        except Exception as e:
            print("Error:", e)
            time.sleep(60)

if __name__ == "__main__":
    main()
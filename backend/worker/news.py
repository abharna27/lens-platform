import sys
import time
from datetime import UTC, datetime
from pathlib import Path

backend_dir = Path(__file__).resolve().parents[1]
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import feedparser

from app.core.db import SessionLocal
from app.core.models import Document, Entity

FEEDS = {
    "TCS.NS": "https://news.google.com/rss/search?q=TCS+stock&hl=en-IN&gl=IN",
    "RELIANCE.NS": "https://news.google.com/rss/search?q=Reliance+Industries+stock&hl=en-IN&gl=IN",
    "INFY.NS": "https://news.google.com/rss/search?q=Infosys+stock&hl=en-IN&gl=IN",
}


def fetch_news_for_symbol(db, symbol: str, feed_url: str):
    entity = db.query(Entity).filter(Entity.symbol == symbol).first()
    if not entity:
        print(f"Skipping {symbol}: not found in entities table")
        return

    feed = feedparser.parse(feed_url)
    inserted = 0

    for entry in feed.entries[:10]:
        existing = db.query(Document).filter(Document.url == entry.link).first()
        if existing:
            continue

        published = datetime(*entry.published_parsed[:6], tzinfo=UTC)
        doc = Document(
            entity_id=entity.id,
            source="Google News RSS",
            title=entry.title,
            url=entry.link,
            published_at=published,
        )
        db.add(doc)
        inserted += 1

    db.commit()
    print(f"{symbol}: inserted {inserted} new articles")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        while True:
            for symbol, url in FEEDS.items():
                fetch_news_for_symbol(db, symbol, url)
            print("Sleeping 10 minutes...")
            time.sleep(600)
    finally:
        db.close()

"""
Crypto news collector.

Pulls from major crypto news RSS feeds - completely free, no API key needed.
RSS doesn't expose like/share counts, so these items are used primarily for
TOPIC and NARRATIVE detection (what's being talked about right now) rather
than engagement-based ranking.
"""
import feedparser
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import NEWS_RSS_FEEDS


def collect():
    all_items = []
    for name, url in NEWS_RSS_FEEDS.items():
        print(f"  [news] fetching {name} ...")
        try:
            feed = feedparser.parse(url)
        except Exception as e:
            print(f"  [news] failed for {name}: {e}")
            continue

        if not feed.entries:
            print(f"  [news] no entries returned for {name} (feed may be blocking bots)")
            continue

        for entry in feed.entries[:20]:
            all_items.append({
                "platform": "news",
                "source": name,
                "title": entry.get("title", ""),
                "text": (entry.get("summary", "") or "")[:500],
                "url": entry.get("link", ""),
                "engagement": {},  # not available via RSS
                "created_utc": entry.get("published", ""),
            })
    print(f"  [news] collected {len(all_items)} articles")
    return all_items


if __name__ == "__main__":
    import json
    print(json.dumps(collect()[:3], indent=2))

"""
Reddit collector.

Uses Reddit's public .json endpoints (e.g. reddit.com/r/Bitcoin/top.json).
No API key, no OAuth, no signup required - this is the most "free" possible
way to pull real engagement data (score, comment count) for viral crypto posts.
"""
import time
import requests
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import REDDIT_SUBREDDITS, REDDIT_TIME_FILTER, REDDIT_LIMIT

HEADERS = {"User-Agent": "crypto-content-ai-research-bot/1.0"}


def fetch_subreddit(subreddit, time_filter=REDDIT_TIME_FILTER, limit=REDDIT_LIMIT):
    url = f"https://www.reddit.com/r/{subreddit}/top.json"
    params = {"t": time_filter, "limit": limit}
    try:
        resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
        resp.raise_for_status()
        posts = resp.json()["data"]["children"]
    except Exception as e:
        print(f"  [reddit] failed for r/{subreddit}: {e}")
        return []

    items = []
    for p in posts:
        d = p.get("data", {})
        if d.get("stickied"):
            continue
        items.append({
            "platform": "reddit",
            "source": f"r/{subreddit}",
            "title": d.get("title", ""),
            "text": (d.get("selftext") or "")[:500],
            "url": f"https://reddit.com{d.get('permalink', '')}",
            "engagement": {
                "score": d.get("score", 0),
                "comments": d.get("num_comments", 0),
                "upvote_ratio": d.get("upvote_ratio", 0),
            },
            "created_utc": d.get("created_utc"),
        })
    return items


def collect():
    all_items = []
    for sub in REDDIT_SUBREDDITS:
        print(f"  [reddit] fetching r/{sub} ...")
        all_items.extend(fetch_subreddit(sub))
        time.sleep(1)  # polite rate limiting
    print(f"  [reddit] collected {len(all_items)} posts")
    return all_items


if __name__ == "__main__":
    import json
    print(json.dumps(collect()[:3], indent=2))

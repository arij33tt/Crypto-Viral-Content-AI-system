"""
YouTube collector.

Uses the official YouTube Data API v3 (free tier: 10,000 quota units/day,
plenty for this use case - one run costs roughly 5 queries x ~100 units
search + 1 unit/video stats lookup).

Get a free key: console.cloud.google.com -> enable "YouTube Data API v3" -> Credentials -> API key
If no key is set, this collector is skipped (system still works on Reddit + News).
"""
import requests
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import YOUTUBE_API_KEY, YOUTUBE_SEARCH_QUERIES, YOUTUBE_MAX_RESULTS

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"


def collect():
    if not YOUTUBE_API_KEY:
        print("  [youtube] no YOUTUBE_API_KEY set - skipping (get a free key at console.cloud.google.com)")
        return []

    all_items = []
    for query in YOUTUBE_SEARCH_QUERIES:
        print(f"  [youtube] searching '{query}' ...")
        try:
            search_resp = requests.get(SEARCH_URL, params={
                "part": "snippet", "q": query, "type": "video",
                "order": "viewCount", "maxResults": YOUTUBE_MAX_RESULTS,
                "key": YOUTUBE_API_KEY,
            }, timeout=15).json()
        except Exception as e:
            print(f"  [youtube] search failed: {e}")
            continue

        if "error" in search_resp:
            print(f"  [youtube] API error: {search_resp['error'].get('message')}")
            continue

        video_ids = [item["id"]["videoId"] for item in search_resp.get("items", [])
                     if "videoId" in item.get("id", {})]
        if not video_ids:
            continue

        try:
            stats_resp = requests.get(VIDEOS_URL, params={
                "part": "statistics,snippet", "id": ",".join(video_ids), "key": YOUTUBE_API_KEY,
            }, timeout=15).json()
        except Exception as e:
            print(f"  [youtube] stats fetch failed: {e}")
            continue

        for v in stats_resp.get("items", []):
            stats = v.get("statistics", {})
            snippet = v.get("snippet", {})
            all_items.append({
                "platform": "youtube",
                "source": query,
                "title": snippet.get("title", ""),
                "text": (snippet.get("description") or "")[:500],
                "url": f"https://youtube.com/watch?v={v['id']}",
                "engagement": {
                    "views": int(stats.get("viewCount", 0)),
                    "likes": int(stats.get("likeCount", 0)),
                    "comments": int(stats.get("commentCount", 0)),
                },
                "created_utc": snippet.get("publishedAt"),
            })
    print(f"  [youtube] collected {len(all_items)} videos")
    return all_items


if __name__ == "__main__":
    import json
    print(json.dumps(collect()[:3], indent=2))

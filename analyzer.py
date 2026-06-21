"""
Analyzer: turns raw collected posts into structured PATTERNS.

It identifies, across all collected content:
  1. Viral hook archetypes (number-list, contrarian, personal-stakes, etc.)
  2. Trending topics/narratives (keyword + n-gram frequency, engagement-weighted)
  3. Common storytelling structures
  4. The single highest-performing examples (used as few-shot grounding for the LLM)

No paid NLP services are used - this is regex + frequency-based, which is
transparent, fast, and free.
"""
import re
from collections import Counter, defaultdict

# ---------------------------------------------------------------------------
# 1. Hook archetypes - each is (name, regex, human description)
# ---------------------------------------------------------------------------
HOOK_PATTERNS = [
    ("number_list", r"^\s*\d+\s+(reasons|ways|signs|things|mistakes|coins|projects|lessons)", "Numbered listicle hook"),
    ("personal_stakes", r"\bi\s+(lost|made|turned|spent|risked)\b.*\$", "Personal money story (I lost/made $X)"),
    ("contrarian", r"\b(everyone (thinks|believes)|nobody is talking about|they'?re wrong|actually)\b", "Contrarian / against-the-crowd take"),
    ("question_hook", r"^\s*(why|what if|is|are|could|will)\b.*\?", "Curiosity-gap question"),
    ("warning_flag", r"\b(red flag|scam|rugpull|be careful|warning|liquidated)\b", "Warning / fear-based hook"),
    ("insider_secret", r"\b(the truth about|what they don'?t want|secret|nobody tells you)\b", "Insider-secret framing"),
    ("comparison", r"\bvs\b|versus", "Head-to-head comparison"),
    ("prediction", r"\b(will|could|next move|before it|2026|2027|prediction)\b", "Bold prediction / forecast"),
    ("watched_studied", r"\bi (watched|studied|analyzed|tracked)\b", "Research-based authority hook ('I studied 100 X')"),
]

# ---------------------------------------------------------------------------
# 2. Topic vocabulary - crypto/web3 narrative keywords
# ---------------------------------------------------------------------------
TOPIC_KEYWORDS = {
    "Bitcoin": ["bitcoin", "btc", "halving"],
    "Ethereum": ["ethereum", "eth", "restaking", "staking"],
    "AI Agents": ["ai agent", "ai-agent", "agentic"],
    "Memecoins": ["memecoin", "meme coin", "moonshot"],
    "DeFi": ["defi", "yield farm", "liquidity pool", "protocol"],
    "RWA (Real World Assets)": ["rwa", "real world asset", "tokeniz"],
    "DePIN": ["depin"],
    "Regulation/SEC": ["sec", "regulat", "bill", "lawsuit"],
    "ETFs": ["etf", "inflow"],
    "Stablecoins": ["stablecoin", "usdc", "usdt"],
    "Altcoins": ["altcoin", "altseason"],
    "NFTs": ["nft"],
    "Trading/Liquidations": ["trading", "liquidat", "leverage"],
    "Security/Hacks": ["hack", "exploit", "rugpull", "scam"],
    "Solana": ["solana", "sol "],
    "Web3 Startups": ["web3 startup", "building", "founder"],
}

STOPWORDS = set("""
a an the is are was were be been being to of in on for with and or but if then
this that these those i you he she it we they my your his her its our their
will would could should can could about as at by from up down out off over
under again further once here there when where why how all any both each
few more most other some such no nor not only own same so than too very just
what which who whom this that what's it's
""".split())


def _normalize(values):
    """min-max normalize a list of non-negative numbers to [0, 1]."""
    if not values:
        return []
    lo, hi = min(values), max(values)
    if hi == lo:
        return [0.5 for _ in values]
    return [(v - lo) / (hi - lo) for v in values]


def compute_engagement_score(item):
    """Composite, platform-aware raw engagement number (not yet normalized)."""
    eng = item.get("engagement", {})
    platform = item["platform"]
    if platform == "reddit":
        return eng.get("score", 0) * 1.0 + eng.get("comments", 0) * 3.0
    if platform == "youtube":
        return eng.get("views", 0) * 1.0 + eng.get("likes", 0) * 5.0 + eng.get("comments", 0) * 10.0
    if platform == "twitter":
        return eng.get("likes", 0) + eng.get("retweets", 0) * 3 + eng.get("replies", 0) * 2
    return 0  # news has no engagement signal


def attach_normalized_scores(items):
    """Add item['norm_score'] (0-1, comparable ACROSS platforms) by normalizing
    within each platform separately, then pooling."""
    by_platform = defaultdict(list)
    for it in items:
        it["raw_engagement_score"] = compute_engagement_score(it)
        by_platform[it["platform"]].append(it)

    for platform, plist in by_platform.items():
        scores = [it["raw_engagement_score"] for it in plist]
        norm = _normalize(scores)
        for it, n in zip(plist, norm):
            it["norm_score"] = n
    return items


def detect_hooks(title):
    title_l = title.lower()
    matched = []
    for name, pattern, desc in HOOK_PATTERNS:
        if re.search(pattern, title_l):
            matched.append(name)
    return matched or ["explainer"]  # default bucket


def detect_topics(title):
    title_l = title.lower()
    matched = []
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(kw in title_l for kw in keywords):
            matched.append(topic)
    return matched


def extract_keyword_bigrams(titles, top_n=15):
    """Frequency-based emergent topic/phrase discovery, independent of the
    curated keyword list above - catches things we didn't think to hardcode."""
    counter = Counter()
    for title in titles:
        words = re.findall(r"[a-zA-Z0-9']+", title.lower())
        words = [w for w in words if w not in STOPWORDS and len(w) > 2]
        for i in range(len(words) - 1):
            bigram = f"{words[i]} {words[i+1]}"
            counter[bigram] += 1
    return counter.most_common(top_n)


def classify_structure(title):
    """Rough storytelling-structure classification."""
    t = title.lower()
    if re.search(r"^\s*\d+\s+\w+", t):
        return "listicle"
    if t.strip().endswith("?"):
        return "question_explainer"
    if re.search(r"\bi (lost|made|turned|watched|studied|built)\b", t):
        return "personal_case_study"
    if re.search(r"\bvs\b|versus", t):
        return "comparison"
    if re.search(r"\b(red flag|warning|scam|be careful)\b", t):
        return "warning_alert"
    if re.search(r"\b(will|could|next|before)\b", t):
        return "prediction"
    return "news_reaction"


def analyze(items):
    items = attach_normalized_scores(items)
    titles = [it["title"] for it in items if it.get("title")]

    hook_counter = Counter()
    hook_engagement = defaultdict(list)
    structure_counter = Counter()
    topic_counter = Counter()
    topic_engagement = defaultdict(list)

    for it in items:
        title = it.get("title", "")
        if not title:
            continue
        score = it.get("norm_score", 0)

        for hook in detect_hooks(title):
            hook_counter[hook] += 1
            hook_engagement[hook].append(score)

        structure_counter[classify_structure(title)] += 1

        topics = detect_topics(title)
        for topic in topics:
            topic_counter[topic] += 1
            topic_engagement[topic].append(score)

    def avg(lst):
        return round(sum(lst) / len(lst), 3) if lst else 0.0

    top_hooks = [
        {
            "pattern": name,
            "description": next(d for n, p, d in HOOK_PATTERNS if n == name) if name != "explainer" else "Straightforward explainer (no strong hook device)",
            "count": count,
            "avg_engagement": avg(hook_engagement[name]),
        }
        for name, count in hook_counter.most_common(8)
    ]

    top_topics = [
        {"topic": name, "count": count, "avg_engagement": avg(topic_engagement[name])}
        for name, count in topic_counter.most_common(8)
    ]

    top_structures = [
        {"structure": name, "count": count}
        for name, count in structure_counter.most_common(6)
    ]

    emergent_phrases = extract_keyword_bigrams(titles, top_n=10)

    top_examples = sorted(
        [it for it in items if it.get("raw_engagement_score", 0) > 0],
        key=lambda x: x["norm_score"], reverse=True
    )[:10]
    top_examples_clean = [
        {"platform": it["platform"], "title": it["title"], "url": it["url"], "engagement": it["engagement"]}
        for it in top_examples
    ]

    return {
        "total_items_analyzed": len(items),
        "top_hooks": top_hooks,
        "top_topics": top_topics,
        "top_structures": top_structures,
        "emergent_phrases": [{"phrase": p, "count": c} for p, c in emergent_phrases],
        "top_examples": top_examples_clean,
    }

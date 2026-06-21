"""
Generator: takes the pattern report from analyzer.py and produces the final
content ideas (5 Reels, 3 YouTube videos, 3 Twitter threads).

Two generation modes, tried in order:
  1. OLLAMA (preferred) - free, local LLM. Produces more creative,
     specific, non-repetitive ideas. Requires Ollama installed + running.
  2. TEMPLATE FALLBACK - zero-dependency, rule-based combinatorial
     generator. Guarantees the system ALWAYS produces valid output even
     with no internet connection and no LLM installed. This is what makes
     the system reliable enough to demo live.
"""
import json
import random
import requests
import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from config import OLLAMA_HOST, OLLAMA_MODEL

SCHEMA_EXAMPLE = {
    "instagram_reels": [
        {"hook": "...", "topic": "...", "angle": "...", "script_outline": ["beat 1", "beat 2", "beat 3"]}
    ],
    "youtube_videos": [
        {"hook": "...", "topic": "...", "angle": "..."}
    ],
    "twitter_threads": [
        {"hook": "...", "topic": "...", "angle": "..."}
    ],
}


def _build_prompt(patterns, brand_context=""):
    top_hooks = ", ".join(f"{h['pattern']} ({h['description']})" for h in patterns["top_hooks"][:5])
    top_topics = ", ".join(t["topic"] for t in patterns["top_topics"][:6])
    top_structures = ", ".join(s["structure"] for s in patterns["top_structures"][:4])
    examples = "\n".join(f"- [{e['platform']}] {e['title']}" for e in patterns["top_examples"][:8])

    return f"""You are a senior viral content strategist for a top Web3/crypto media brand
({brand_context or "a multi-platform crypto education and growth brand"}).

Based on REAL pattern analysis of currently viral crypto content, here is what's working right now:

TOP-PERFORMING HOOK STYLES: {top_hooks}
TRENDING TOPICS/NARRATIVES: {top_topics}
COMMON STORYTELLING STRUCTURES: {top_structures}

ACTUAL HIGH-ENGAGEMENT EXAMPLES FROM THIS WEEK:
{examples}

TASK: Generate NEW, original viral crypto content ideas (do not copy the examples above,
use them only as inspiration for style/structure). Output STRICT JSON ONLY, no preamble,
no markdown code fences, matching exactly this schema:

{json.dumps(SCHEMA_EXAMPLE, indent=2)}

Requirements:
- "instagram_reels": exactly 5 ideas, each MUST include a "script_outline" (3-5 short beats)
- "youtube_videos": exactly 3 ideas
- "twitter_threads": exactly 3 ideas
- Every "hook" must be a punchy, specific opening line (not generic)
- Every idea must reference a SPECIFIC trending topic from the list above, not vague crypto talk
- Vary the hook styles across ideas - don't reuse the same pattern repeatedly
- Output ONLY the JSON object, nothing else.
"""


def _call_ollama(prompt):
    try:
        resp = requests.post(
            f"{OLLAMA_HOST}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False,
                  "format": "json", "options": {"temperature": 0.9}},
            timeout=180,
        )
        resp.raise_for_status()
        raw = resp.json().get("response", "")
        return raw
    except Exception as e:
        print(f"  [generator] Ollama unavailable ({e}) - using free rule-based fallback generator")
        return None


def _parse_llm_json(raw_text):
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.replace("json\n", "", 1)
    try:
        data = json.loads(cleaned)
        assert "instagram_reels" in data and "youtube_videos" in data and "twitter_threads" in data
        return data
    except Exception as e:
        print(f"  [generator] could not parse LLM output as valid JSON ({e}) - using fallback")
        return None


# ---------------------------------------------------------------------------
# Rule-based fallback generator (zero dependencies, always works)
# ---------------------------------------------------------------------------
HOOK_TEMPLATES = {
    "personal_stakes": "I {verb} ${amount} on {topic}. Here's exactly what happened",
    "contrarian": "Everyone thinks {topic} is over. They're wrong, and here's the proof",
    "question_hook": "Why is nobody talking about what's happening with {topic} right now?",
    "warning_flag": "RED FLAG: here's what nobody is telling you about {topic}",
    "number_list": "{n} things about {topic} that will change how you see crypto",
    "insider_secret": "The truth about {topic} that influencers won't tell you",
    "comparison": "{topic} vs everything else: which one actually wins in 2026?",
    "prediction": "What's about to happen to {topic} in the next 30 days",
    "watched_studied": "I analyzed 100 {topic} projects. Here's the pattern nobody sees",
    "explainer": "{topic}, explained in under 60 seconds",
}

ANGLE_TEMPLATES = [
    "Open with the hook as on-screen text + voiceover, cut to a fast-paced explainer using 3 quick data points, end on a cliffhanger CTA driving to the next post.",
    "Personal-story framing: cold open on the result (loss or win), rewind to show the decision, close with the lesson as a quotable one-liner.",
    "Myth vs reality split-screen structure: state the common belief, then debunk it with on-chain/market evidence in real time.",
    "Countdown format building suspense toward the most surprising point, saved for last to maximize watch-through.",
    "News-jack the current headline, then pivot to 'what this actually means for you' to make it actionable rather than just informational.",
]

SCRIPT_BEAT_TEMPLATES = [
    "Hook (0-3s): deliver the hook line as bold on-screen text + punchy voiceover",
    "Context (3-10s): 1-sentence setup so newcomers aren't lost",
    "Core insight (10-35s): the 'aha' moment - data point, chart, or story beat",
    "Twist/proof (35-50s): evidence or counter-example that makes it credible",
    "CTA (50-60s): clear next step - follow for part 2 / comment your take / link in bio",
]


def _fallback_idea(patterns, used_hooks, idx, with_script=False):
    hooks_pool = [h["pattern"] for h in patterns["top_hooks"]] or list(HOOK_TEMPLATES.keys())
    topics_pool = [t["topic"] for t in patterns["top_topics"]] or ["Web3"]

    hook_name = hooks_pool[idx % len(hooks_pool)]
    topic = topics_pool[(idx * 2) % len(topics_pool)]
    topic_display = topic.split("/")[0].split(" (")[0]  # cleaner phrasing inside a sentence
    template = HOOK_TEMPLATES.get(hook_name, HOOK_TEMPLATES["explainer"])

    hook_text = template.format(
        topic=topic_display,
        verb=random.choice(["lost", "made", "turned"]),
        amount=random.choice(["5,000", "25,000", "100"]),
        n=random.choice([3, 5, 7]),
    )

    idea = {
        "hook": hook_text,
        "topic": topic,
        "angle": ANGLE_TEMPLATES[idx % len(ANGLE_TEMPLATES)],
    }
    if with_script:
        idea["script_outline"] = SCRIPT_BEAT_TEMPLATES
    return idea


def _fallback_generate(patterns):
    used = set()
    reels = [_fallback_idea(patterns, used, i, with_script=True) for i in range(5)]
    yt = [_fallback_idea(patterns, used, i + 5, with_script=False) for i in range(3)]
    threads = [_fallback_idea(patterns, used, i + 8, with_script=False) for i in range(3)]
    return {"instagram_reels": reels, "youtube_videos": yt, "twitter_threads": threads}


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------
def generate(patterns, brand_context="", force_fallback=False):
    if not force_fallback:
        prompt = _build_prompt(patterns, brand_context)
        raw = _call_ollama(prompt)
        parsed = _parse_llm_json(raw)
        if parsed:
            parsed["_generated_by"] = f"ollama:{OLLAMA_MODEL}"
            return parsed

    result = _fallback_generate(patterns)
    result["_generated_by"] = "rule_based_fallback"
    return result

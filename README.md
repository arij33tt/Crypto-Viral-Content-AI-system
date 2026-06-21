# Crypto Viral Content AI

AI-powered system that collects viral crypto content, figures out what makes it work, and generates new content ideas for Instagram Reels, YouTube videos, and Twitter/X threads.

Runs entirely on free tools. No paid APIs required.

## What it does

1. **Collects** viral crypto content from Reddit, YouTube, and crypto news RSS feeds
2. **Analyzes** the data for hook patterns, trending topics, and storytelling structures
3. **Generates** 5 Instagram Reel ideas, 3 YouTube video ideas, and 3 Twitter thread ideas — each with a hook, topic, angle, and (for Reels) a script outline

## Requirements

- Python 3.9+
- Ollama (recommended). The LLM is what reads the pattern analysis and writes the content ideas; set up at least one of these before running.

The system also includes a basic rule-based generator as a safety net, so a demo does not hard-crash if the LLM happens to be unreachable mid-run. That's resilience, not an intended way to use the system — run it with Ollama.

## Setup

```bash
pip install -r requirements.txt
```

This gets the scraping and analysis working. For real AI-generated ideas (not just templates), also set up Ollama or Gemini below.

## Setting up Ollama (the AI part)

This step is what makes the system actually AI-powered. Pick one:

1. **Ollama** — free, runs locally. Install from ollama.com, then run this command --> `ollama pull llama3.2`


The code checks for Ollama first, and only drops to the rule-based fallback if it is not reachable — that fallback is there so the pipeline doesn't crash outright, not as a substitute for actually running the AI.

## Quick test (no API keys, no internet needed)

```bash
python main.py --mock
```

Runs the full pipeline on sample data and writes results to `output/`. Open `output/content_ideas.md`.

## Running with real data

```bash
python main.py
```

Reddit and the news feeds need no setup at all. YouTube needs a free API key:

1. Go to console.cloud.google.com, enable "YouTube Data API v3", create an API key
2. `cp .env.example .env` and paste it in as `YOUTUBE_API_KEY`

Skip YouTube with `python main.py --sources reddit news`.

Other flags:
```bash
python main.py --no-llm                          # force the rule-based generator
python main.py --brand "your brand description"  # add context for the LLM prompt
```

## Dashboard

```bash
streamlit run app.py
```

Same pipeline as a browser UI — pick sources from the sidebar, hit Generate, watch it run, browse results across tabs, download the output.

## Deploying

Streamlit Community Cloud has a free tier built for exactly this:

1. Push the repo to GitHub
2. share.streamlit.io → Create app → point it at your repo, set main file to `app.py`
3. Add `YOUTUBE_API_KEY` / `GEMINI_API_KEY` under Settings → Secrets if you want live data and LLM-generated ideas on the deployed version (see `.streamlit/secrets.toml.example` for the format)

Ollama can't run on free hosting, so the deployed app falls through to Gemini if a key is set, otherwise the rule-based generator.

## How the analysis works

`analyzer.py` checks titles against nine common hook types — numbered lists, "I lost/made $X" personal stories, contrarian takes, warnings, predictions, and so on — tags each post with a topic from a crypto/web3 keyword list plus an unsupervised word-pair frequency pass for anything not on that list, and classifies the overall structure (listicle, case study, comparison, etc).

Engagement is normalized within each platform before comparing across platforms, since YouTube views and Reddit upvotes aren't on the same scale.

That pattern report gets fed into the LLM prompt as grounding, so ideas come from what's actually performing well right now rather than from nothing.

## Project structure

```
main.py                    CLI entrypoint
app.py                     Streamlit dashboard
config.py                  settings, API key handling
analyzer.py                pattern detection
generator.py                Ollama / fallback idea generation
collectors/
  reddit_collector.py      public JSON endpoints, no auth
  youtube_collector.py     YouTube Data API v3
  news_collector.py        RSS feeds
data/mock_data.json        sample data for offline testing
```

## Notes

- Twitter/X isn't included — its API no longer has a usable free search tier.
- News RSS doesn't expose engagement numbers, so those items feed topic detection but not the engagement-weighted hook ranking.
- Reddit and some RSS feeds occasionally block requests from cloud/datacenter IPs, which can affect live scraping once deployed. Mock mode always works regardless of where it's hosted.

## Tech stack

Python, requests, feedparser, Streamlit, pandas. Regex/stdlib for analysis, no paid NLP APIs. Ollama or Gemini for generation.

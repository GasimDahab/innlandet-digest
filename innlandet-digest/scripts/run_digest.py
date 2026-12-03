#!/usr/bin/env python3
"""
Innlandet Public Announcements Digest - Walking Skeleton
Stage 1: Fetch and parse RSS
Stage 2: Filter and extract structured items
Stage 3: Generate plain-language digest (rule-based for skeleton; agent in full version)
"""

import json
import argparse
import sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from xml.etree import ElementTree as ET
from email.utils import parsedate_to_datetime

import requests
from llm_summarizer import llm_summarize
from safe_ops import check_budget, human_gate

RSS_FEEDS = [
    {
        "url": "https://www.statsforvalteren.no/innlandet/nyheter/rss",
        "source": "Statsforvalteren i Innlandet"
    },
    {
        "url": "https://www.nrk.no/innlandet/siste.rss",
        "source": "NRK Innlandet"
    }
]
OUTPUT_DIR = Path(__file__).parent.parent / "output"
CONTEXT_DIR = Path(__file__).parent.parent / "context"

OSLO = ZoneInfo("Europe/Oslo")

def format_oslo_date(raw_date: str) -> str:
    """Parse RSS date and return clean Oslo local time string."""
    if not raw_date:
        return ""
    try:
        # Try ISO format first (atom:updated)
        if "T" in raw_date:
            dt = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
        else:
            # RFC 822 style (pubDate)
            dt = parsedate_to_datetime(raw_date)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=OSLO)
        local = dt.astimezone(OSLO)
        return local.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return raw_date.strip()

# Relevance keywords for local public services (citizen-facing)
RELEVANT_KEYWORDS = [
    "høring", "plan", "regulering", "vei", "veg", "bru", "trafikk",
    "miljø", "natur", "landbruk", "skole", "barnehage", "bolig", "helse",
    "innlandet", "kommune", "fylke", "statsforvalteren", "offentlig",
    "arrangement", "møte", "tilskudd", "støtte"
]


def fetch_rss(url: str) -> str:
    """Stage 1: Fetch raw RSS."""
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    return resp.text


def parse_items(xml_text: str, source_name: str) -> list[dict]:
    """Stage 2: Parse into structured items."""
    root = ET.fromstring(xml_text)
    # Handle possible namespaces
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    items = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        desc = (item.findtext("description") or "").strip()
        # Prefer atom:updated if present
        updated = item.findtext("atom:updated", namespaces=ns) or item.findtext("pubDate") or ""
        items.append({
            "title": title,
            "link": link,
            "description": desc[:500],  # truncate
            "date": format_oslo_date(updated),
            "source": source_name
        })
    return items


def is_relevant(item: dict) -> bool:
    text = (item["title"] + " " + item["description"]).lower()
    return any(kw in text for kw in RELEVANT_KEYWORDS)


def plain_summary(item: dict) -> str:
    """Stage 3: Produce short plain-language summary (deterministic for skeleton)."""
    desc = item["description"].strip()
    title = item["title"].strip()
    # Prefer description; fall back to title
    text = desc if len(desc) >= 20 else title
    # Take first sentence or first 250 chars
    first = text.split(".")[0].strip()
    if len(first) > 250:
        first = first[:247] + "..."
    if len(first) < 15:
        first = (title + ". " + desc)[:250]
    return first if first else title


def generate_digest(items: list[dict], language: str = "no") -> dict:
    """Stage 3: Filter + LLM (or fallback) summarisation."""
    relevant = [it for it in items if is_relevant(it)]
    digest_items = []
    for it in relevant[:10]:  # limit for skeleton
        digest_items.append({
            "title": it["title"],
            "link": it["link"],
            "date": it["date"],
            "plain_summary": llm_summarize(it, language=language),
            "category": "public_announcement",  # placeholder; agent would classify
            "source": it["source"]
        })
    return {
        "generated_at": datetime.now(OSLO).strftime("%Y-%m-%d %H:%M"),
        "source_feed": ", ".join(f["url"] for f in RSS_FEEDS),
        "total_items_fetched": len(items),
        "relevant_items": len(digest_items),
        "items": digest_items
    }


def main():
    parser = argparse.ArgumentParser(description="Innlandet Digest")
    parser.add_argument("--lang", default="no", choices=["no", "en", "pl"],
                        help="Summary language: no (Norwegian), en (English), pl (Polish)")
    args = parser.parse_args()
    language = args.lang

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Stage 1: Fetching RSS feeds...")
    all_items = []
    for feed in RSS_FEEDS:
        print(f"  Fetching {feed['source']}...")
        try:
            xml = fetch_rss(feed["url"])
            items = parse_items(xml, feed["source"])
            print(f"  Parsed {len(items)} items from {feed['source']}")
            all_items.extend(items)
        except Exception as e:
            print(f"  Warning: failed to fetch {feed['source']}: {e}")
    
    print(f"Total parsed: {len(all_items)} items")
    print("Stage 3: Filtering and summarizing...")
    if not check_budget(len(all_items)):
        print("Aborting run due to kill switch.")
        sys.exit(1)
    digest = generate_digest(all_items, language=language)
    human_gate(digest)
    
    out_json = OUTPUT_DIR / "digest.json"
    out_md = OUTPUT_DIR / "digest.md"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(digest, f, ensure_ascii=False, indent=2)
    
    # Markdown for human reading
    md_lines = [
        f"# Innlandet Public Announcements Digest",
        f"*Generated: {digest['generated_at']}*",
        f"*Source: {digest['source_feed']}*",
        f"*Relevant items: {digest['relevant_items']} / {digest['total_items_fetched']}*",
        ""
    ]
    for i, it in enumerate(digest["items"], 1):
        md_lines.append(f"## {i}. {it['title']}")
        md_lines.append(f"- **Source:** {it['source']}")
        md_lines.append(f"- **Date:** {it['date']}")
        md_lines.append(f"- **Link:** {it['link']}")
        md_lines.append(f"- **Plain summary:** {it['plain_summary']}")
        md_lines.append("")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    
    print(f"Output written to {out_json} and {out_md}")
    print(json.dumps({"relevant_count": digest["relevant_items"], "output_files": [str(out_json), str(out_md)]}, indent=2))


if __name__ == "__main__":
    main()

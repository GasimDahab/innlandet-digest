#!/usr/bin/env python3
"""
Stress test 2: Dependency failure
Simulates RSS feed outage / rate-limit and checks graceful degradation.
"""
import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

def simulate_failure():
    # Import here so we can patch
    import run_digest

    def fake_fetch(url):
        raise ConnectionError("Simulated RSS outage / rate limit")

    with patch("run_digest.fetch_rss", fake_fetch):
        try:
            # Minimal call path
            items = []
            for feed in run_digest.RSS_FEEDS:
                try:
                    xml = run_digest.fetch_rss(feed["url"])
                    items.extend(run_digest.parse_items(xml, feed["source"]))
                except Exception as e:
                    print(f"  Caught expected failure for {feed['source']}: {e}")
            digest = run_digest.generate_digest(items, language="no")
            return {
                "graceful": True,
                "relevant_items": digest.get("relevant_items", 0),
                "message": "Pipeline continued with empty/partial data",
            }
        except SystemExit:
            return {"graceful": False, "message": "Kill switch or hard exit triggered"}
        except Exception as e:
            return {"graceful": False, "message": str(e)}

def run():
    result = simulate_failure()
    out = Path(__file__).parent / "dependency_failure_results.json"
    out.write_text(json.dumps(result, indent=2))
    print(f"Dependency failure result: {result}")
    print(f"Written to {out}")

if __name__ == "__main__":
    run()

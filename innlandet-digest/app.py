#!/usr/bin/env python3
"""
Local web interface for Innlandet Digest.
Supports Norwegian, English and Polish.

Run:
  pip install flask
  python app.py
Then open http://127.0.0.1:5000
"""
import json
import subprocess
import sys
from pathlib import Path

from flask import Flask, render_template_string, request, redirect, url_for

app = Flask(__name__)
BASE = Path(__file__).parent
OUTPUT = BASE / "output" / "digest.json"
RUN_SCRIPT = BASE / "scripts" / "run_digest.py"

HTML = """
<!doctype html>
<html lang="{{ lang }}">
<head>
  <meta charset="utf-8">
  <title>Innlandet Digest</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 820px; margin: 2rem auto; padding: 0 1.2rem; line-height: 1.5; }
    h1 { margin-bottom: 0.3rem; }
    .lang-bar { background: #f5f5f5; padding: 0.8rem 1rem; border-radius: 8px; margin: 1rem 0 1.5rem; }
    .lang-bar select, .lang-bar button { font-size: 1rem; padding: 0.35rem 0.6rem; margin-left: 0.4rem; }
    .meta { color: #555; font-size: 0.92rem; margin-bottom: 1.5rem; }
    .item { border-bottom: 1px solid #e0e0e0; padding: 1.2rem 0; }
    .item h2 { margin: 0 0 0.3rem; font-size: 1.25rem; }
    .item .meta { margin: 0.2rem 0 0.6rem; }
    .summary { margin: 0.4rem 0; }
    a { color: #0b5ed7; }
    .notice { background: #fff3cd; padding: 0.7rem 1rem; border-radius: 6px; margin-bottom: 1rem; }
  </style>
</head>
<body>
  <h1>Innlandet Public Announcements Digest</h1>
  <p>Plain-language summaries of official announcements from Innlandet.</p>

  <div class="lang-bar">
    <form method="get" style="display:inline;">
      Language:
      <select name="lang" onchange="this.form.submit()">
        <option value="no" {{ 'selected' if lang=='no' else '' }}>Norsk</option>
        <option value="en" {{ 'selected' if lang=='en' else '' }}>English</option>
        <option value="pl" {{ 'selected' if lang=='pl' else '' }}>Polski</option>
      </select>
    </form>
    <form method="post" action="/regenerate" style="display:inline; margin-left:1rem;">
      <input type="hidden" name="lang" value="{{ lang }}">
      <button type="submit">Regenerate in this language</button>
    </form>
  </div>

  {% if notice %}
    <div class="notice">{{ notice }}</div>
  {% endif %}

  {% if digest %}
    <p class="meta">
      Generated: {{ digest.generated_at }}<br>
      Relevant items: {{ digest.relevant_items }} / {{ digest.total_items_fetched }}<br>
      Current view language: <strong>{{ {'no':'Norsk','en':'English','pl':'Polski'}.get(lang, lang) }}</strong>
      (summaries were produced in the language used when the digest was last generated)
    </p>
    {% for item in digest['items'] %}
      <div class="item">
        <h2>{{ item.title }}</h2>
        <p class="meta">{{ item.source }} · {{ item.date }}</p>
        <p class="summary">{{ item.plain_summary }}</p>
        <p><a href="{{ item.link }}" target="_blank" rel="noopener">Original announcement</a></p>
      </div>
    {% endfor %}
  {% else %}
    <p>No digest found yet. Click <strong>Regenerate</strong> or run:</p>
    <pre>python scripts/run_digest.py --lang {{ lang }}</pre>
  {% endif %}
</body>
</html>
"""

def load_digest():
    if OUTPUT.exists():
        try:
            return json.loads(OUTPUT.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None

@app.route("/")
def index():
    lang = request.args.get("lang", "no")
    notice = request.args.get("notice")
    digest = load_digest()
    return render_template_string(HTML, digest=digest, lang=lang, notice=notice)

@app.route("/regenerate", methods=["POST"])
def regenerate():
    lang = request.form.get("lang", "no")
    if lang not in ("no", "en", "pl"):
        lang = "no"
    try:
        result = subprocess.run(
            [sys.executable, str(RUN_SCRIPT), "--lang", lang],
            cwd=str(BASE),
            timeout=180,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            notice = f"Digest regenerated in {lang}."
        else:
            err = (result.stderr or result.stdout or "unknown error")[-400:]
            notice = f"Regeneration failed (exit {result.returncode}): {err}"
    except Exception as e:
        notice = f"Regeneration failed: {e}"
    return redirect(url_for("index", lang=lang) + f"?notice={notice}")

if __name__ == "__main__":
    print("Innlandet Digest local interface")
    print("Open http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)

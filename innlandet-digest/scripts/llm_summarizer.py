#!/usr/bin/env python3
"""
LLM summarisation stage for the Innlandet Digest harness.
Supports Norwegian (default), English and Polish.
Loads context from context/agent_instructions.md.
Falls back to deterministic summary if no API key is available.
"""
import os
from pathlib import Path

CONTEXT_FILE = Path(__file__).parent.parent / "context" / "agent_instructions.md"

LANG_INSTRUCTIONS = {
    "no": "Write a short plain-Norwegian summary (max {max_words} words). Do not invent any facts.",
    "en": "Write a short plain-English summary (max {max_words} words). Do not invent any facts.",
    "pl": "Write a short plain-Polish summary (max {max_words} words). Do not invent any facts. Odpowiedz po polsku.",
}

def load_context() -> str:
    if CONTEXT_FILE.exists():
        return CONTEXT_FILE.read_text(encoding="utf-8")
    return "Summarise official announcements clearly. Do not invent facts."

def llm_summarize(item: dict, language: str = "no", max_words: int = 80) -> str:
    """
    Agent stage: produce plain-language summary in the requested language.
    language: 'no' (Norwegian), 'en' (English), 'pl' (Polish)
    """
    language = language.lower() if language else "no"
    if language not in LANG_INSTRUCTIONS:
        language = "no"

    context = load_context()
    title = item.get("title", "")
    desc = item.get("description", "")
    source = item.get("source", "")

    instr = LANG_INSTRUCTIONS[language].format(max_words=max_words)
    prompt = f"""{context}

Announcement to summarise:
Title: {title}
Source: {source}
Description: {desc}

{instr}
"""

    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        try:
            import requests
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 200,
                    "temperature": 0.2,
                },
                timeout=30,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
            if text.upper().startswith("REJECT"):
                return ""
            return text
        except Exception as e:
            print(f"LLM call failed ({e}), falling back to deterministic summary")
    
    # Deterministic fallback – also honour REJECT for clearly irrelevant items
    combined = (title + " " + desc).lower()
    reject_keywords = ["fotball", "ham-kam", "ski", "konsert", "kjendis", "været", "vær ", "omsetning", "bedrift øker"]
    if any(k in combined for k in reject_keywords) or (not title.strip() and not desc.strip()):
        return ""  # treat as REJECT
    text = desc if len(desc) >= 20 else title
    first = text.split(".")[0].strip()
    if len(first) > 200:
        first = first[:197] + "..."
    if len(first) < 15:
        first = (title + ". " + desc)[:200]
    prefix = {"en": "[EN] ", "pl": "[PL] "}.get(language, "")
    return prefix + (first if first else title)

#!/usr/bin/env python3
"""
Safe-operation controls for the Innlandet Digest harness.
"""
import os
from pathlib import Path

MAX_ITEMS_PER_RUN = 50          # Item-count kill switch
MAX_TOKENS_ESTIMATE = 8000     # Rough token budget note (not enforced in this version)          # Cost control / kill switch
MAX_SUMMARY_LENGTH = 300        # Prevent runaway output
HUMAN_APPROVAL_REQUIRED = True  # Human-in-the-loop before external publication

def check_budget(item_count: int) -> bool:
    """Kill switch: halt if item count exceeds budget."""
    if item_count > MAX_ITEMS_PER_RUN:
        print(f"KILL SWITCH: item count {item_count} exceeds budget {MAX_ITEMS_PER_RUN}")
        return False
    return True

def permission_scope():
    """Document what the agent may do."""
    return {
        "read": ["RSS feeds", "context/ files", "local test cases"],
        "write": ["output/ directory only"],
        "execute": ["python scripts", "no shell beyond defined pipeline"],
        "denied": ["arbitrary web requests", "writing outside output/", "modifying context/"]
    }

def secrets_policy():
    return "API keys must be supplied via environment variables (OPENAI_API_KEY). Never committed to the repository."

def human_gate(digest: dict) -> bool:
    """Human-in-the-loop gate before any external publication."""
    if HUMAN_APPROVAL_REQUIRED:
        print("HUMAN GATE: Digest generated.")
        print("Run 'python scripts/approve.py' after manual review to mark as approved.")
        print("No output is considered published until the APPROVED flag exists.")
        return False
    return True

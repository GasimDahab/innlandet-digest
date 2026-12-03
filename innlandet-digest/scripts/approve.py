#!/usr/bin/env python3
"""
Human approval step.
After a digest is generated, run this script to mark it as approved.
Creates output/APPROVED flag. The pipeline itself never publishes.
"""
from pathlib import Path
from datetime import datetime

FLAG = Path(__file__).parent.parent / "output" / "APPROVED"
FLAG.parent.mkdir(exist_ok=True)
FLAG.write_text(f"Approved at {datetime.now().isoformat()}\n", encoding="utf-8")
print("Digest marked as APPROVED. Manual review completed.")
print(f"Flag written to {FLAG}")

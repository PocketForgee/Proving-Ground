"""Print the character count of each field in SUBMISSION_FORM.md (limit 1024)."""
import re
from pathlib import Path

text = Path(__file__).with_name("SUBMISSION_FORM.md").read_text(encoding="utf-8")
for title, body in re.findall(r"^## (.+?)\n\n(.*?)(?=\n## |\Z)", text, re.S | re.M):
    n = len(body.strip())
    print(f"{title}: {n} chars {'OK' if n <= 1024 else 'TOO LONG'}")

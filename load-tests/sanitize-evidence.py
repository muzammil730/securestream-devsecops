import json
import re
from pathlib import Path

pattern = re.compile(
    r'eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'
)

root = Path("docs/evidence")

for name in [
    "phase7-baseline-k6.json",
    "phase7-tuned-k6.json",
    "phase7-preflight.json"
]:
    p = root / name
    original = p.read_text()
    cleaned, count = pattern.subn("REDACTED_JWT", original)

    before = json.loads(original)
    after = json.loads(cleaned)

    assert before["metrics"] == after["metrics"]
    assert not pattern.search(cleaned)

    p.write_text(cleaned)
    print(f"PASS | {name} | Tokens redacted: {count}")
    print("PASS | Performance metrics unchanged")

print("SUCCESS | Benchmark evidence sanitized")

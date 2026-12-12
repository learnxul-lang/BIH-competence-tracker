"""Run only repository-authored teaching examples in CI; never learner code."""
import ast
import json
import subprocess
import sys
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "project" / "learning" / "mastery_content.json"
data = json.loads(path.read_text(encoding="utf-8"))
count = 0
for unit, note in data.items():
    for i, example in enumerate(note["examples"], 1):
        ast.parse(example["code"])
        proc = subprocess.run([sys.executable, "-I", "-c", example["code"]],
                              text=True, capture_output=True, timeout=30, check=False)
        if proc.returncode or proc.stdout.strip() != example["output"].strip():
            raise SystemExit(f"{unit}/{i}: expected {example['output']!r}, got {proc.stdout.strip()!r}; {proc.stderr}")
        count += 1
assert count == 68
print(f"Validated {count} authored example outputs.")

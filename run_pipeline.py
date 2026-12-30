import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

for step in (["src/ingest.py", "92"], ["src/transform.py"], ["src/train.py"]):
    print(f"\nRunning {step[0]} ...", flush=True)
    subprocess.run([sys.executable, *step], cwd=ROOT, check=True)

print("\nDone.")
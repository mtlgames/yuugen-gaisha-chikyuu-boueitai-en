"""check.py: the repo's one-command check: every test file and the text lint, side by side. The pre-commit hook runs this."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def run(cmd):
    p = subprocess.run(PY + cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8")
    return cmd, p


jobs = [["-m", "pytest", "-q", "-p", "no:cacheprovider", f"tests/{t.name}"] for t in sorted((ROOT / "tests").glob("test_*.py"))]
jobs.append(["tools/phase6_check.py", "--commit"])  # strict text lint and the review records
failed = 0
with ThreadPoolExecutor(4) as pool:
    for cmd, p in pool.map(run, jobs):
        last = (p.stdout.strip().splitlines() or [""])[-1]
        print(p.stdout if p.returncode else f"{cmd[-1] if 'pytest' in cmd else 'text check'}: {last}", flush=True)
        failed += p.returncode != 0
sys.exit(failed > 0)

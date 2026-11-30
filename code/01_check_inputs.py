"""Check that the downloaded source files are the ones used for the article (SHA-256 against data/MANIFEST.csv).

Exits with status 1 if a file is missing or differs. SAMHSA may revise historical files; results can then differ slightly.
"""
import csv
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DATA, MANIFEST


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


problems = 0
with open(MANIFEST, newline='') as f:
    for row in csv.DictReader(f):
        path = DATA / row['file']
        if not path.exists():
            print(f'MISSING    {row["file"]}')
            problems += 1
            continue
        same = sha256(path) == row['sha256']
        print(f'{"OK" if same else "DIFFERENT":10s} {row["file"]}')
        problems += not same
sys.exit(1 if problems else 0)

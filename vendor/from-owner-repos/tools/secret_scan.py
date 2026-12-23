#!/usr/bin/env python3
"""Fail if secret-like patterns appear. Usage: secret_scan.py [path]"""
import re, sys
from pathlib import Path
PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
]
SKIP = {".git", "__pycache__", "output", ".venv", "node_modules"}
def scan(root: Path) -> list[str]:
    hits = []
    for p in root.rglob("*"):
        if any(part in SKIP for part in p.parts) or not p.is_file():
            continue
        if p.name == "secret_scan.py":
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pat in PATTERNS:
            if pat.search(text):
                hits.append(f"{p}: {pat.pattern[:40]}")
    return hits
if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    hits = scan(root)
    print("\n".join(hits) if hits else "secret_scan: clean")
    sys.exit(1 if hits else 0)

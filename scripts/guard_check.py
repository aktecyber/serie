#!/usr/bin/env python3
"""Prueft, ob eine Aenderung innerhalb der Leitplanken des Technikers liegt.

Aufruf: git diff --name-only | python3 scripts/guard_check.py
Exit-Code 0 = ok, 1 = Verstoss.
Verbotenes (protected) hat immer Vorrang vor Erlaubtem (allowed).
"""
import fnmatch
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def check(files: list[str], guard: dict) -> list[str]:
    problems = []
    for f in files:
        f = f.strip().replace("\\", "/")
        if not f:
            continue
        if any(fnmatch.fnmatch(f, p) for p in guard["protected"]):
            problems.append(f"{f}: gesperrt")
        elif not any(fnmatch.fnmatch(f, a) for a in guard["allowed"]):
            problems.append(f"{f}: ausserhalb des erlaubten Bereichs")
    return problems


def main() -> int:
    guard = json.loads((ROOT / "techniker_guard.json").read_text(encoding="utf-8"))
    problems = check(sys.stdin.read().splitlines(), guard)
    if problems:
        print("VERSTOSS:")
        for p in problems:
            print(" -", p)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

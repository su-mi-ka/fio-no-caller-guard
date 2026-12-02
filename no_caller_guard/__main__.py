# -*- coding: utf-8 -*-
"""python -m no_caller_guard <dir or file>... [--pattern REGEX] [--allow NAME=REASON]...

Exit 0 when every wiring-shaped function has a caller, 1 when some do not (they are listed), 2 on bad arguments.
"""
from __future__ import annotations

import argparse
import re
import sys

from . import 既定の形, 孤児を探す


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="no-caller-guard", description="Find wiring-shaped functions that nothing calls.")
    p.add_argument("roots", nargs="+", help="directories or .py files to scan (callers are looked for in all of them)")
    p.add_argument("--pattern", default=None, help="regex of wiring-shaped names (default: %(default)s → built-in)")
    p.add_argument("--allow", action="append", default=[], metavar="NAME=REASON",
                   help="an intended entry point and why (at least 10 characters)")
    a = p.parse_args(argv)
    許す: dict[str, str] = {}
    for item in a.allow:
        名, _, 訳 = item.partition("=")
        許す[名.strip()] = 訳.strip()
    try:
        形 = re.compile(a.pattern) if a.pattern else 既定の形
        孤児 = 孤児を探す(a.roots, 形=形, 許す=許す)
    except (ValueError, re.error) as e:
        print(f"no-caller-guard: {e}", file=sys.stderr)
        return 2
    if not 孤児:
        print("no-caller-guard: every wiring-shaped function has a caller")
        return 0
    print("no-caller-guard: wiring-shaped functions that nothing calls:")
    for 名, 場 in 孤児.items():
        print(f"  {名}  ({場})")
    print("Connect a caller, fold the function, or --allow NAME=REASON if it is meant to be an entry point.")
    return 1


if __name__ == "__main__":
    sys.exit(main())

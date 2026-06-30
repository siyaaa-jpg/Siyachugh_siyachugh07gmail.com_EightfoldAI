"""Thin CLI surface: point it at input files (+ optional config) -> JSON."""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Optional

from .config import load_config
from .pipeline import run


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="unifier",
        description="Unify messy candidate sources into one canonical profile.",
    )
    parser.add_argument("inputs", nargs="+", help="source files (csv/json/txt/pdf/docx)")
    parser.add_argument("--config", help="output projection config (JSON)")
    parser.add_argument("--out", help="write JSON here instead of stdout")
    args = parser.parse_args(argv)

    config = load_config(args.config) if args.config else None
    outputs, _profiles = run(args.inputs, config)

    if not outputs:
        print("No candidate profiles could be built from the given inputs.",
              file=sys.stderr)
        return 1

    # One candidate -> emit the object; many -> emit a list.
    result = outputs[0] if len(outputs) == 1 else outputs
    text = json.dumps(result, indent=2, ensure_ascii=False)

    if args.out:
        parent = os.path.dirname(os.path.abspath(args.out))
        os.makedirs(parent, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(f"Wrote {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

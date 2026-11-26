#!/usr/bin/env python3
"""master_prompt.py — the prompt that has Claude build a master in Webflow.

    ./master_prompt.py clinic --site "Clinic master"
    ./master_prompt.py trades --out masters/prompts/trades.txt

Create an empty site in Webflow first (no API can do that below Enterprise),
connect Claude to Webflow (Claude's Connectors -> Webflow), then paste this
prompt into Claude. It builds the one-page master with every data-field
attribute, the accent colour variables and no CMS — the structure
check_master.py and fill.py expect. Refine the look by hand afterwards.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from pipeline import master
except ImportError as exc:
    if "pipeline" not in str(exc):
        raise
    sys.exit("\nmaster_prompt.py could not find the 'pipeline' package.\n"
             "Run it from inside the project folder, with pipeline/ beside it.\n")


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="master_prompt.py", description=__doc__.split("\n")[0])
    p.add_argument("shape", choices=sorted(master.SHAPE_LABELS))
    p.add_argument("--site", help="the Webflow site's name, so Claude picks the right one")
    p.add_argument("--out", help="also write the prompt to this file")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    prompt = master.build_prompt(args.shape, site_name=args.site)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(prompt, encoding="utf-8")
        print(f"Written to {out}\n")
    print(prompt)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""check_master.py — is a Webflow export ready to be a master?

    ./check_master.py masters/clinic

Unzip the Webflow code export into masters/<shape>/ and run this. It lists
every field the fill step needs, found or missing, checks list templates,
image slots, the accent colour variable, and that no CMS Collection List was
exported. Exit code 0 means fill.py can use it.

The contract it checks is in pipeline/master.py (and
docs/briefs/brief-automated-previews.md, Part 0).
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
    sys.exit("\ncheck_master.py could not find the 'pipeline' package.\n"
             "Run it from inside the project folder, with pipeline/ beside it.\n")


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="check_master.py", description=__doc__.split("\n")[0])
    p.add_argument("folder", help="the unzipped export, e.g. masters/clinic")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    report = master.check(Path(args.folder))
    print(master.format_report(report))
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())

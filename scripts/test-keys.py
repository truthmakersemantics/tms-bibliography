#!/usr/bin/env python3
"""Check citation keys against the project naming rules."""

from lib.citation_keys import expected_keys
import sys
from lib.bibliography import arguments, read_bib, report


def citation_keys(records):
    for old, expected in expected_keys(records).items():
        if old != expected:
            yield f"{old}: expected {expected} (see templates/citation-keys.md)"


if __name__ == "__main__":
    args = arguments(__doc__)
    records, _ = read_bib(args.bib)
    sys.exit(report("keys", citation_keys(records), len(records)))

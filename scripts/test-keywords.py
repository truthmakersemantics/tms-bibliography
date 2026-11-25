#!/usr/bin/env python3
"""Check that every bibliography entry has keywords."""

import sys
from lib.bibliography import arguments, read_bib, report, plain


def keywords(records):
    for _, key, fields in records:
        tags = fields.get("keywords", "").split(",")
        if not all(plain(tag).strip() for tag in tags):
            yield f"{key}: missing or empty keywords"


if __name__ == "__main__":
    args = arguments(__doc__)
    records, _ = read_bib(args.bib)
    sys.exit(report("keywords", keywords(records), len(records)))

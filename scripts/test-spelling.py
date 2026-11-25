#!/usr/bin/env python3
"""Check titles, publication names and keywords against an English word list."""

import os
import re
from pathlib import Path
import sys
from lib.bibliography import arguments, read_bib, report, plain


def spelling(records):
    dictionary = Path(os.environ.get("WORDLIST", "/usr/share/dict/words"))
    if not dictionary.is_file():
        yield f"English word list missing: {dictionary}; set WORDLIST (see scripts/README.md)"
        return
    words = {word.strip().casefold() for word in dictionary.read_text(encoding="utf-8").splitlines()}
    allowlist = Path(__file__).with_name("spelling-allowlist.txt")
    words.update(line.split("#", 1)[0].strip().casefold()
                 for line in allowlist.read_text(encoding="utf-8").splitlines())
    for _, key, fields in records:
        for name in ("title", "booktitle", "journaltitle", "keywords"):
            tokens = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", plain(fields.get(name, "")))
            unknown = set()
            for token in tokens:
                word = token.casefold()
                if word.endswith(("'s", "’s")):
                    word = word[:-2]
                if word not in words:
                    unknown.add(token)
            if unknown:
                yield f"{key}: {name}: {', '.join(sorted(unknown))}"


if __name__ == "__main__":
    args = arguments(__doc__)
    records, _ = read_bib(args.bib)
    sys.exit(report("spelling", spelling(records), len(records)))

#!/usr/bin/env python3
"""Find duplicate keys/fields/DOIs/publications, empty values and placeholders."""

import re
import sys
from collections import Counter, defaultdict
from lib.bibliography import arguments, entries, read_bib, report, plain, fingerprint
from lib.test_output import result


def duplicates(records):
    seen = defaultdict(list)
    for _, key, fields in records:
        seen[("citation key", key)].append(key)
        doi = fields.get("doi", "").strip().casefold()
        doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi)
        if doi:
            seen[("DOI", doi)].append(key)
        # Initials and full given names should match. A different year may
        # represent a different edition, so do not merge across years.
        names = fields.get("author", fields.get("editor", ""))
        surnames = " ".join(name.split(",")[0] for name in names.split(" and "))
        identity = tuple(fingerprint(value) for value in (
            surnames, fields.get("title", ""), fields.get("date", "")[:4]
        ))
        if all(identity):
            seen[("author/title/year", identity)].append(key)
    for (kind, _), keys in seen.items():
        if len(keys) > 1:
            yield f"possible duplicate {kind}: {', '.join(keys)}"


def lint(path):
    raw = list(entries(path, reject_duplicate_fields=True))
    for key, count in Counter(key for _, key, _ in raw).items():
        if count > 1:
            yield f"duplicate citation key: {key}"
    for _, key, fields in raw:
        for name, value in fields.items():
            if not plain(value).strip() or re.search(r"<[^>]+>", value):
                yield f"{key}: empty value or template placeholder in {name}"
    records, _ = read_bib(path)
    yield from duplicates(records)


if __name__ == "__main__":
    args = arguments(__doc__)
    try:
        count = len(list(entries(args.bib)))
        sys.exit(report("lint", lint(args.bib), count))
    except (OSError, ValueError) as error:
        result(False, f'lint: {error}')
        sys.exit(1)

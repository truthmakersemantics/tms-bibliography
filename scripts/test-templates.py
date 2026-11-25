#!/usr/bin/env python3
"""Check all entries against the required fields in the templates."""

import re
from pathlib import Path
import sys
from lib.bibliography import arguments, read_bib, report, plain, entries


def templates(records, path):
    aliases = {"year": "date", "journal": "journaltitle",
               "school": "institution", "address": "location"}
    declarations = re.findall(r"^% Required (\w+): (.+)$",
                              Path(path).read_text(encoding="utf-8"), re.M)
    required = {
        kind: {aliases.get(name.strip(), name.strip()) for name in names.split(",")}
        for kind, names in declarations
    }
    examples = list(entries(path, reject_duplicate_fields=True))
    if {kind for kind, _, _ in examples} != required.keys():
        yield "templates: each example type needs a Required declaration"
    if len(required) != len(declarations):
        yield "templates: duplicate Required declaration"
    if len({key for _, key, _ in examples}) != len(examples):
        yield "templates: duplicate example key"
    for kind, key, fields in records:
        if kind == "thesis":
            kind = {"mathesis": "mastersthesis", "phdthesis": "phdthesis"}.get(
                fields.get("type"), kind
            )
        elif kind == "report":
            kind = "techreport"
        if kind not in required:
            yield f"{key}: no template for @{kind}"
            continue
        needed = required[kind].copy()
        if fields.get("pubstate") in {"inpress", "forthcoming"}:
            needed.discard("date")
        for name in sorted(needed):
            if not plain(fields.get(name, "")).strip():
                yield f"{key}: @{kind} requires {name}"


if __name__ == "__main__":
    args = arguments(__doc__)
    records, _ = read_bib(args.bib)
    schema = Path(__file__).resolve().parents[1] / "templates/templates.bib"
    sys.exit(report("templates", templates(records, schema), len(records)))

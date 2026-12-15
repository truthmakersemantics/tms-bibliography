#!/usr/bin/env python3
"""Check classic BibTeX syntax, then the BibLaTeX data model with Biber."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from lib.bibliography import arguments, read_bib, report
from lib.test_output import result


def classic_syntax(path):
    # A parsing-only style accepts the source's entry types without imposing
    # plain.bst's formatting or field requirements on BibLaTeX records.
    with tempfile.TemporaryDirectory(prefix='tms-bibtex-') as work:
        work = Path(work)
        shutil.copyfile(path, work / 'source.bib')
        kinds = {kind.lower() for kind in re.findall(
            r'(?im)^\s*@(\w+)\s*[{(]', Path(path).read_text())}
        kinds -= {'comment', 'string', 'preamble'}
        (work / 'syntax.bst').write_text('ENTRY { title } {} {}\n' + ''.join(
            'FUNCTION {' + kind + '} {}\n' for kind in sorted(kinds)
        ) + 'READ\n')
        (work / 'syntax.aux').write_text(
            '\\relax\n\\citation{*}\n\\bibstyle{syntax}\n\\bibdata{source}\n')
        result = subprocess.run([os.environ.get('BIBTEX', 'bibtex'), 'syntax'], cwd=work,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                encoding='utf-8', errors='replace')
        if result.returncode:
            yield result.stdout.strip()


def validation(records, log):
    undated = {key for _, key, fields in records
               if fields.get("pubstate") in {"inpress", "forthcoming"}
               and not fields.get("date")}
    for line in log.splitlines():
        issue = re.search(r"\b(WARN|ERROR) - (.*)", line)
        if not issue:
            continue
        # Biber's default model requires dates even for accepted, undated work.
        # Suppress only this exact warning, and only with an explicit pubstate.
        missing_date = re.fullmatch(
            r"Datamodel: \w+ entry '([^']+)' \(.+\): Missing mandatory field - "
            r"one of 'date, year' must be defined", issue[2]
        )
        if issue[1] == "WARN" and missing_date and missing_date[1] in undated:
            continue
        yield issue[2]


if __name__ == "__main__":
    args = arguments(__doc__)
    try:
        records, log = read_bib(args.bib, validate=True)
        problems = list(classic_syntax(args.bib)) + list(validation(records, log))
        sys.exit(report("bibtex", problems, len(records)))
    except (OSError, ValueError) as error:
        result(False, f'bibtex: {error}')
        sys.exit(1)

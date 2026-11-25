#!/usr/bin/env python3
"""Require a DOI or an explicit no-doi comment on every entry."""

import sys
from lib.bibliography import arguments, report
from lib.doi_policy import doi_policy


if __name__ == '__main__':
    args = arguments(__doc__)
    try:
        records, policies, problems = doi_policy(args.bib)
        absent = sum('no-doi' in flags for flags in policies.values())
        print(f'{absent} entries explicitly confirmed to have no DOI.')
        sys.exit(report('doi-presence', problems, len(records)))
    except (OSError, ValueError) as error:
        sys.exit(f'FAIL doi-presence: {error}')

#!/usr/bin/env python3
"""Require a DOI or an explicit no-doi comment on every entry."""

import sys
from lib.bibliography import arguments, report
from lib.doi_policy import doi_policy
from lib.test_output import result


if __name__ == '__main__':
    args = arguments(__doc__)
    try:
        records, policies, problems = doi_policy(args.bib)
        absent = sum('no-doi' in flags for flags in policies.values())
        status = report('doi-presence', problems, len(records))
        print(f'  {absent} entries explicitly confirmed to have no DOI.')
        sys.exit(status)
    except (OSError, ValueError) as error:
        result(False, f'doi-presence: {error}')
        sys.exit(1)

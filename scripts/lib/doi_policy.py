"""Read DOI review comments without adding fields to the bibliographic data."""

import re
from .bibliography import entries

DOI_PATTERN = re.compile(r'10\.\d{4,9}/\S+', re.I)
FLAGS = {'no-doi', 'skip-author'}


def doi_policy(path):
    comments = []
    records = list(entries(path, reject_duplicate_fields=True, comments=comments))
    if not records:
        raise ValueError('bibliography has no entries')
    policies = {key: {} for _, key, _ in records}
    problems = []
    for comment in comments:
        if not comment.startswith('doi-check'):
            continue
        match = re.fullmatch(r'doi-check:\s*([^;\s]+);\s*([a-z-]+);\s*(\S.*)', comment, re.S)
        if not match or match[2] not in FLAGS:
            problems.append('invalid DOI comment; use "@Comment{doi-check: KEY; FLAG; reason}"')
            continue
        key, flag, reason = match.groups()
        if key not in policies:
            problems.append(f'{key}: DOI comment refers to an unknown citation key')
            continue
        if flag in policies[key]:
            problems.append(f'{key}: repeated DOI flag {flag}')
        policies[key][flag] = ' '.join(reason.split())
    for _, key, fields in records:
        flags = policies[key]
        doi = fields.get('doi', '').strip()
        if doi and not DOI_PATTERN.fullmatch(doi):
            problems.append(f'{key}: expected a bare DOI, got {doi!r}')
        if doi and 'no-doi' in flags:
            problems.append(f'{key}: DOI present but also marked no-doi')
        if not doi:
            if 'no-doi' not in flags:
                problems.append(f'{key}: missing DOI; add it or confirm absence with a no-doi comment')
            if flags.keys() - {'no-doi'}:
                problems.append(f'{key}: author exceptions require a DOI')
    return records, policies, problems

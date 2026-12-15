#!/usr/bin/env python3
"""Compare DOI registry metadata with the bibliography; report website access separately."""

import argparse
import csv
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit

from lib.doi_policy import doi_policy
from lib.test_output import progress, result

USER_AGENT = 'tms-bibliography-check/1.0 (https://truthmakersemantics.github.io/publications/)'
CSL = 'application/vnd.citationstyles.csl+json'


def normalized(value):
    value = html.unescape(re.sub(r'<[^>]+>', '', value))
    value = value.casefold().translate(str.maketrans({
        'ł': 'l', 'ø': 'o', 'æ': 'ae', 'œ': 'oe', 'ð': 'd', 'þ': 'th',
    }))
    return ''.join(char for char in unicodedata.normalize('NFKD', value) if char.isalnum())


def full_title(entry):
    # Crossref can supply subtitles separately, including in its CSL export.
    parts = []
    for field in ('title', 'subtitle'):
        value = entry.get(field) or ''
        if isinstance(value, list):
            value = value[0] if value else ''
        parts.append(value.strip())
    title, subtitle = parts
    if subtitle and not normalized(title).endswith(normalized(subtitle)):
        return ': '.join(part for part in parts if part)
    return title


def first_author(entry):
    author = entry.get('author', [{}])[0] if entry.get('author') else {}
    return author.get('family', author.get('literal', '').split(',')[0])


def family_name(name):
    name = re.sub(r'^(?:(?:van|von|de|da|del|della|den|der|di|du|la|le|ten|ter)\s+)+',
                  '', name, flags=re.I)
    return normalized(name)


def request(url, accept, timeout, body=False):
    # curl uses the system TLS support; certificate verification remains enabled.
    with tempfile.TemporaryDirectory(prefix='tms-doi-') as work:
        output = Path(work) / 'response'
        command = [os.environ.get('CURL', 'curl'), '-q', '--location', '--silent',
                   '--show-error', '--max-time', str(timeout), '--max-redirs', '10',
                   '--proto', '=http,https', '--proto-redir', '=http,https',
                   '--user-agent', USER_AGENT, '--header', 'Accept: ' + accept,
                   '--output', str(output) if body else os.devnull,
                   '--write-out', '%{http_code}\n%{url_effective}', url]
        result = subprocess.run(command, capture_output=True, encoding='utf-8')
        status, _, destination = result.stdout.partition('\n')
        return dict(status=int(status or 0) if not result.returncode else 0,
                    url=destination or url, error=result.stderr.strip(),
                    body=output.read_text(encoding='utf-8', errors='replace')
                    if body and output.exists() else '')


def fetch(doi, timeout):
    url = 'https://doi.org/' + quote(doi, safe='/')
    landing = request(url, 'text/html', timeout)
    response = request(url, CSL, timeout, body=True)
    metadata = None
    try:
        candidate = json.loads(response['body'])
        if 200 <= response['status'] < 300 and isinstance(candidate, dict) and candidate.get('title'):
            metadata = candidate
    except ValueError:
        pass
    if metadata is None:
        response = request('https://api.crossref.org/works/' + quote(doi, safe=''),
                           'application/json', timeout, body=True)
        try:
            candidate = json.loads(response['body']).get('message')
            if 200 <= response['status'] < 300 and isinstance(candidate, dict) and candidate.get('title'):
                metadata = candidate
        except (ValueError, AttributeError):
            pass
    return landing, metadata, response


def assess(entry, policy, landing, metadata, response):
    code, destination = landing['status'], landing['url']
    redirected = urlsplit(destination).hostname not in {'doi.org', 'dx.doi.org', None}
    notes, status = [], 'PASS'
    if code in {404, 410}:
        landing_status = 'BROKEN'
    elif code in {401, 403, 429} and redirected:
        landing_status = 'BLOCKED'
    elif not 200 <= code < 300 or not redirected:
        landing_status = 'UNAVAILABLE'
    else:
        landing_status = 'OK'
    bib_title = full_title(entry)
    registry_title, registry_author = '', ''
    if metadata:
        registry_title = full_title(metadata)
        registry_author = first_author(metadata)
        if normalized(bib_title) != normalized(registry_title):
            status = 'FAIL'
            notes.append(f'title mismatch: bib={bib_title!r}; registry={registry_title!r}')
        if entry.get('author') and family_name(first_author(entry)) != family_name(registry_author):
            comparison = f'bib={first_author(entry)!r}; registry={registry_author!r}'
            if policy.get('skip-author'):
                if status == 'PASS':
                    status = 'REVIEWED'
                notes.append('author comparison skipped: ' + comparison + '; ' + policy['skip-author'])
            else:
                status = 'FAIL'
                notes.append('first author mismatch: ' + comparison)
        registered_doi = metadata.get('DOI', '')
        if registered_doi and registered_doi.casefold() != entry['DOI'].casefold():
            status = 'FAIL'
            notes.append(f'DOI mismatch: bib={entry["DOI"]!r}; registry={registered_doi!r}')
    else:
        status = 'INCOMPLETE'
        if code in {404, 410} and not redirected:
            status = 'FAIL'
            notes.append(f'DOI resolver returned HTTP {code}: DOI not found')
        notes.append('registry metadata unavailable: ' + (response['error'] or f'HTTP {response["status"]}'))
    return dict(key=entry['id'], doi=entry['DOI'], status=status,
                landing_status=landing_status, landing_http=code, landing_url=destination,
                landing_error=landing['error'], registry_http=response['status'],
                registry_url=response['url'], bib_title=bib_title,
                registry_title=registry_title, bib_author=first_author(entry),
                registry_author=registry_author, notes='; '.join(notes),
                checked_at=datetime.now(timezone.utc).isoformat(timespec='seconds'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bib', nargs='?', type=Path, default=Path('data/tms.bib'))
    parser.add_argument('--report', type=Path, default=Path('build/tests/doi-report.tsv'))
    parser.add_argument('--timeout', type=float, default=20)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    _, policies, problems = doi_policy(args.bib)
    if problems:
        for problem in problems:
            result(False, 'doi: ' + problem)
        return 1
    export = subprocess.run([os.environ.get('PANDOC', 'pandoc'), str(args.bib),
                             '-f', 'biblatex', '-t', 'csljson'],
                            capture_output=True, encoding='utf-8', check=True)
    records = json.loads(export.stdout)
    if not records:
        result(False, 'doi: bibliography has no entries')
        return 1
    # Remove the previous report so an interrupted/offline run cannot appear current.
    if args.report.exists():
        args.report.unlink()
    connection = request('https://doi.org/', 'text/html', args.timeout)
    if connection['status'] == 0:
        result(False, 'doi: INCOMPLETE; doi.org is unreachable. ' + connection['error'])
        return 2
    results = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending = {}
        for entry in records:
            if entry.get('DOI'):
                pending[pool.submit(fetch, entry['DOI'], args.timeout)] = entry
            else:
                results[entry['id']] = dict(key=entry['id'], status='SKIP',
                    bib_title=entry.get('title', ''), bib_author=first_author(entry),
                    notes='no DOI: ' + policies[entry['id']]['no-doi'],
                    checked_at=datetime.now(timezone.utc).isoformat(timespec='seconds'))
        print(f'Checking {len(pending)} DOIs live; {len(results)} confirmed without a DOI.', flush=True)
        progress(0, len(pending), 'DOIs checked')
        for index, future in enumerate(as_completed(pending), 1):
            entry = pending[future]
            results[entry['id']] = assess(entry, policies[entry['id']], *future.result())
            progress(index, len(pending), 'DOIs checked')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    fields = ['key', 'doi', 'status', 'landing_status', 'landing_http', 'landing_url',
              'landing_error', 'registry_http', 'registry_url', 'bib_title',
              'registry_title', 'bib_author', 'registry_author', 'notes', 'checked_at']
    with args.report.open('w', encoding='utf-8', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=fields, delimiter='\t')
        writer.writeheader()
        writer.writerows(results[entry['id']] for entry in records)
    counts = Counter(row['status'] for row in results.values())
    for entry in records:
        row = results[entry['id']]
        if row['status'] in {'FAIL', 'INCOMPLETE'}:
            result(False, f"{row['status']} {row['key']}: {row['notes']}")
    result(not (counts['FAIL'] or counts['INCOMPLETE']), 'doi: ' + ', '.join(f'{counts[name]} {name}'
          for name in ('PASS', 'REVIEWED', 'FAIL', 'INCOMPLETE', 'SKIP')))
    pages = Counter(row.get('landing_status') for row in results.values())
    print('Website access (informational): ' + ', '.join(f'{pages[name]} {name}'
          for name in ('OK', 'BLOCKED', 'BROKEN', 'UNAVAILABLE')))
    print(f'Details: {args.report}')
    return 1 if counts['FAIL'] else 2 if counts['INCOMPLETE'] else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print()
        result(False, f'doi: {error}')
        sys.exit(1)

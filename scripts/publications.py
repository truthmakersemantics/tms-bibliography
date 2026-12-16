#!/usr/bin/env python3
"""Build the Hugo publications data from the same bibliography as the PDF."""

import argparse
import csv
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from lib.bibliography import plain, read_bib
from keywords import keyword_facets


def csv_rows(name):
    with (Path('data') / name).open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


def addition_dates():
    """First committed appearance, independent of publication year or later edits."""
    if subprocess.check_output(['git', 'rev-parse', '--is-shallow-repository']).strip() == b'true':
        raise ValueError('Addition dates require a full checkout (fetch-depth: 0)')
    renames = {r['old_key']: r['new_key'] for r in csv_rows('citation-key-renames.csv')}
    history = subprocess.check_output([
        'git', 'log', '--reverse', '--format=%x1e%cs', '--no-color', '--no-renames', '-U0',
        '--', 'data/bib/tms.bib', 'data/tms.bib'], encoding='utf-8')
    dates = {}
    for commit in history.split('\x1e')[1:]:
        date, _, diff = commit.partition('\n')
        legacy = False
        for line in diff.splitlines():
            if line.startswith('+++ '):
                legacy = line == '+++ b/data/bib/tms.bib'
            match = re.match(r'^\+\s*@\w+\s*[{(]\s*(TMS:[^,\s]+)\s*,', line)
            if match:
                key = match[1]
                # Some old keys have since been reused for different works.
                dates.setdefault(renames.get(key, key) if legacy else key, date)
    return dates


def names(people):
    names = [p.get('literal') or ' '.join(p[k] for k in (
        'given', 'dropping-particle', 'non-dropping-particle', 'family', 'suffix'
    ) if p.get(k)) for p in people]
    return ', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else names[0]


def venue(record, fields):
    source = fields.get('journaltitle') or fields.get('booktitle')
    if not source:
        return ' · '.join(filter(None, (record.get('genre'), record.get('publisher'),
                                       fields.get('howpublished'))))
    text = plain(source)
    if record.get('volume'):
        text += ' ' + str(record['volume'])
    if record.get('issue'):
        text += '(' + str(record['issue']) + ')'
    if record.get('page'):
        text += ', ' + str(record['page']).replace('-', '–')
    elif fields.get('eid'):
        text += ', Article ' + fields['eid']
    return text


def publications(records):
    dates = addition_dates()
    facets = keyword_facets(Path('data/keywords.csv'))
    aliases = {alias.strip(): row['keyword'] for row in csv_rows('keywords.csv')
               for alias in row['aliases'].split(';') if alias.strip()}
    # CSL supplies parsed names and identifiers. Biber preserves title casing
    # and fields such as article numbers that CSL leaves out.
    bib, _ = read_bib('data/tms.bib')
    source = {key: fields for _, key, fields in bib}
    if len(records) != len(bib) or {r['id'] for r in records} != source.keys():
        raise ValueError('CSL export and bibliography do not match')
    works = []
    counts = Counter()
    years = Counter()
    for r in records:
        key = r['id']
        fields = source[key]
        parts = r.get('issued', {}).get('date-parts') or [[]]
        year = parts[0][0] if parts[0] else None
        if year:
            years[year] += 1
        keywords = []
        for label in fields['keywords'].split(','):
            label = label.strip()
            term = aliases.get(label, label)
            keywords.append(dict(label=label, term=term, facet=facets[term]))
        counts.update({k['term'] for k in keywords})
        doi = r.get('DOI', '')
        url = 'https://doi.org/' + quote(doi, safe='/():;') if doi else r.get('URL', '')
        people = r.get('author') or r['editor']
        authors = names(people) + ('' if r.get('author') else ' (ed.)')
        sort_name = people[0].get('family') or authors
        works.append(dict(key=key, title=plain(fields['title']), authors=authors, sortName=sort_name,
                          year=year, venue=venue(r, fields), doi=doi, url=url,
                          added=dates.get(key, ''), keywords=keywords))
    latest = max(w['added'] for w in works)
    recent = sum(bool(latest) and w['added'] == latest for w in works)
    terms = [dict(term=term, count=counts[term], facet=facets[term])
             for term in facets if term in counts]
    histogram = [dict(year=y, count=years[y]) for y in range(min(years), max(years)+1)]
    return dict(works=sorted(works, key=lambda w: -(w['year'] or 0)), terms=terms,
                latest=latest, recent=recent, years=histogram, peak=max(years.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csl', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    data = publications(json.loads(args.csl.read_text(encoding='utf-8')))
    args.output.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n',
                           encoding='utf-8')
    print(f"{len(data['works'])} publications, {len(data['terms'])} keywords, "
          f"{data['recent']} added on {data['latest']}")

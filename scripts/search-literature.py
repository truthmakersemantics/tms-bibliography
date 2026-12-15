#!/usr/bin/env python3
"""Find bibliography candidates using cached Crossref, Semantic Scholar and OpenAlex searches."""

import argparse
import csv
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlencode

from lib.bibliography import read_bib, plain
from lib.citation_keys import ascii_text, key_base

PROVIDERS = ('crossref', 'semantic-scholar', 'openalex')
USER_AGENT = 'tms-bibliography-discovery/0.1 (https://truthmakersemantics.github.io/)'


def clean(value):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>', '', str(value or ''))).split())


def fingerprint(value):
    return re.sub(r'[^a-z0-9]', '', ascii_text(clean(value)).lower())


def bare_doi(value):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', value or '', flags=re.I).lower()


def surname(value):
    first = value.split(' and ')[0]
    return fingerprint(first.split(',')[0] if ',' in first else first.split()[-1] if first else '')


class Cache:
    def __init__(self, args):
        self.args, self.requests, self.hits, self.last_request = args, 0, 0, 0
        self.used = []

    def get(self, url, headers=(), secret_params=None):
        # Credentials never enter the cache key, cache contents or run report.
        path = self.args.cache / (hashlib.sha256(url.encode()).hexdigest() + '.json')
        cached = json.loads(path.read_text()) if path.exists() else None
        fresh = cached and time.time() - cached['fetched_at'] < self.args.ttl_days * 86400
        if cached and (self.args.offline or (fresh and not self.args.refresh)):
            self.hits += 1
            self.used.append({'url': url, 'fetched_at': cached['fetched_at'], 'cached': True})
            return cached['data']
        if self.args.offline:
            raise RuntimeError('cache miss in offline mode')
        time.sleep(max(0, self.args.delay - (time.monotonic() - self.last_request)))
        request_url = url + (('&' if '?' in url else '?') + urlencode(secret_params) if secret_params else '')
        command = [os.environ.get('CURL', 'curl'), '-q', '--silent', '--show-error',
                   '--location', '--max-time', str(self.args.timeout),
                   '--proto', '=https', '--proto-redir', '=https',
                   '--user-agent', USER_AGENT, '--write-out', '\n%{http_code}']
        for header in headers:
            command += ['--header', header]
        result = subprocess.run(command + [request_url], capture_output=True, text=True)
        self.last_request = time.monotonic()
        self.requests += 1
        body, _, status = result.stdout.rpartition('\n')
        if result.returncode:
            raise RuntimeError(f'curl failed (exit {result.returncode}); check connectivity/TLS')
        if status != '200':
            raise RuntimeError(f'HTTP {status}; no response cached; retry later or check API access')
        data, fetched = json.loads(body), time.time()
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps({'url': url, 'fetched_at': fetched, 'data': data},
                                       ensure_ascii=False), encoding='utf-8')
        temporary.replace(path)
        self.used.append({'url': url, 'fetched_at': fetched, 'cached': False})
        return data


def queries(args):
    if args.query:
        return [(value, '') for value in args.query]
    with args.terms.open(encoding='utf-8', newline='') as source:
        rows = list(csv.DictReader(source))
    return list(dict.fromkeys((r['term'], r.get('context', '')) for r in rows
                             if r['scope'] == 'core' or args.include_related))


def search(provider, terms, cache, args, log):
    # Crossref uses ranked token search. The other APIs combine phrases into one
    # OR query, reducing repeat requests while preserving the selected terms.
    if provider == 'crossref':
        jobs = [' '.join(filter(None, pair)) for pair in terms]
    else:
        joiner, conjunction = (' | ', ' + ') if provider == 'semantic-scholar' else (' OR ', ' AND ')
        jobs = [joiner.join('(' + conjunction.join('"' + p.replace('"', '') + '"'
                            for p in pair if p) + ')' for pair in terms)]
    for query in jobs:
        record = dict(provider=provider, query=query, pages=0, retrieved=0, total=None, complete=False)
        log.append(record)
        cursor = '*'
        for page in range(1, args.max_pages + 1):
            headers, secrets = [], {}
            if provider == 'crossref':
                url = 'https://api.crossref.org/works?' + urlencode({
                    'query.title': query, 'rows': 1000, 'cursor': cursor})
            elif provider == 'semantic-scholar':
                params = {'query': query, 'fields': 'title,authors,year,externalIds,abstract,venue,journal,publicationTypes,url,publicationDate'}
                if page > 1:
                    params['token'] = cursor
                url = 'https://api.semanticscholar.org/graph/v1/paper/search/bulk?' + urlencode(params)
                if os.environ.get('SEMANTIC_SCHOLAR_API_KEY'):
                    headers = ['x-api-key: ' + os.environ['SEMANTIC_SCHOLAR_API_KEY']]
            else:
                url = 'https://api.openalex.org/works?' + urlencode({
                    'search': query, 'per_page': 100, 'page': page})
                if os.environ.get('OPENALEX_API_KEY'):
                    secrets['api_key'] = os.environ['OPENALEX_API_KEY']
            try:
                data = cache.get(url, headers, secrets)
                if provider == 'crossref':
                    data = data['message']
                    items, total, cursor = data['items'], data['total-results'], data.get('next-cursor')
                elif provider == 'semantic-scholar':
                    items, total, cursor = data['data'], data['total'], data.get('token')
                else:
                    items, total = data['results'], data['meta']['count']
                    cursor = page + 1 if page * 100 < total else None
                record.update(pages=page, total=total, retrieved=record['retrieved'] + len(items))
                for item in items:
                    yield convert(provider, item), {'provider': provider, 'query': query, 'url': url}
                if not items or not cursor or record['retrieved'] >= total:
                    record['complete'] = True
                    break
            except (RuntimeError, ValueError, KeyError, TypeError, OSError) as error:
                record['error'] = str(error)
                print(f'{provider}: {error}', file=sys.stderr)
                # Stop this provider rather than repeat failures for every term.
                return
        print(f"{provider}: {record['retrieved']}/{record['total']} results; "
              f"{'complete' if record['complete'] else 'CAPPED/INCOMPLETE'}", flush=True)


def convert(provider, item):
    def first(value):
        return value[0] if isinstance(value, list) and value else value if isinstance(value, str) else ''

    if provider == 'crossref':
        title = clean(first(item.get('title', [])))
        subtitle = clean(first(item.get('subtitle', [])))
        if subtitle and subtitle.lower() not in title.lower():
            title += ': ' + subtitle
        authors = ['{}, {}'.format(a.get('family', ''), a.get('given', '')).strip(', ')
                   if a.get('family') else a.get('name', '') for a in item.get('author', [])]
        editors = ['{}, {}'.format(a.get('family', ''), a.get('given', '')).strip(', ')
                   if a.get('family') else a.get('name', '') for a in item.get('editor', [])]
        date = item.get('published-print', item.get('published', item.get('issued', {})))
        parts = date.get('date-parts', [[]])
        year = parts[0][0] if parts and parts[0] else None
        fields = dict(title=title, author=' and '.join(authors), editor=' and '.join(editors), year=year,
                      doi=bare_doi(item.get('DOI')), publisher=item.get('publisher'),
                      volume=item.get('volume'), number=item.get('issue'),
                      pages=item.get('page'), eid=item.get('article-number'), url=item.get('URL'),
                      isbn=first(item.get('ISBN', [])))
        kind = {'journal-article': 'article', 'book-chapter': 'incollection',
                'proceedings-article': 'inproceedings', 'book': 'book',
                'monograph': 'book', 'edited-book': 'collection',
                'dissertation': 'misc'}.get(item.get('type'), 'misc')
        containers = item.get('container-title', [])
        # Crossref commonly lists a book series before the chapter's book.
        venue = clean(containers[-1]) if containers else ''
        if len(containers) > 1 and kind == 'incollection':
            fields['series'] = clean(containers[0])
        abstract, identity = clean(item.get('abstract', '')), item.get('URL', '')
    elif provider == 'semantic-scholar':
        journal = item.get('journal') or {}
        fields = dict(title=item.get('title'), author=' and '.join(a['name'] for a in item.get('authors', [])),
                      year=item.get('year'), doi=bare_doi((item.get('externalIds') or {}).get('DOI')),
                      volume=journal.get('volume'), pages=journal.get('pages'), url=item.get('url'))
        types = item.get('publicationTypes') or []
        kind = 'article' if 'JournalArticle' in types else 'inproceedings' if 'Conference' in types else 'book' if 'Book' in types else 'misc'
        venue = journal.get('name') or item.get('venue') or ''
        abstract, identity = clean(item.get('abstract')), item.get('url', '')
    else:
        source = (item.get('primary_location') or {}).get('source') or {}
        biblio = item.get('biblio') or {}
        pages = '--'.join(str(biblio[p]) for p in ('first_page', 'last_page') if biblio.get(p))
        fields = dict(title=item.get('title'), author=' and '.join(a['author']['display_name'] for a in item.get('authorships', [])),
                      year=item.get('publication_year'), doi=bare_doi(item.get('doi')),
                      volume=biblio.get('volume'), number=biblio.get('issue'), pages=pages,
                      url=(item.get('primary_location') or {}).get('landing_page_url') or item.get('id'))
        # A database's "dissertation" label does not establish the degree.
        kind = {'article': 'article', 'book-chapter': 'incollection', 'book': 'book',
                'dissertation': 'misc'}.get(item.get('type'), 'misc')
        venue = source.get('display_name', '')
        words = [(position, word) for word, positions in (item.get('abstract_inverted_index') or {}).items() for position in positions]
        abstract, identity = ' '.join(word for _, word in sorted(words)), item.get('id', '')
    if venue:
        fields['journal' if kind == 'article' else 'booktitle' if kind in {'incollection', 'inproceedings'} else 'howpublished'] = venue
    fields = {key: clean(value) for key, value in fields.items() if value is not None and str(value).strip()}
    if fields.get('pages'):
        fields['pages'] = re.sub(r'(?<=\d)[–-]+(?=\d)', '--', fields['pages'])
    return dict(kind=kind, fields=fields, abstract=abstract, source_id=identity)


def tex(value):
    replacements = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}',
                    '%': r'\%', '&': r'\&', '#': r'\#', '_': r'\_',
                    '$': r'\$', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(replacements.get(char, char) for char in value)


def bib_value(name, value):
    if name in {'doi', 'url'}:
        # These fields are verbatim in BibLaTeX; TeX-escaping underscores
        # would change the identifier. Escape only BibTeX delimiters as URIs.
        return value.replace('\\', '%5C').replace('{', '%7B').replace('}', '%7D')
    return tex(value)


def write_candidates(path, candidates, known_keys):
    used = set(known_keys)
    blocks = ['% Unreviewed search results: verify relevance, publication status, metadata and versions.\n'
              '% Generated candidates are never merged into data/tms.bib.\n']
    for candidate in candidates:
        fields = candidate['fields']
        author = fields.get('author', fields.get('editor', '')).split(' and ')[0]
        family = author.split(',')[0] if ',' in author else author.split()[-1] if author else 'Unknown'
        try:
            base = key_base(dict(author=family, title=fields['title']))
        except ValueError:
            base = 'TMS:UNKXXX'
            candidate['key_needs_review'] = True
        collision = any(re.fullmatch(re.escape(base) + r'(?:-[1-9][0-9]*)?', old) for old in used)
        key, suffix = (base + '-1', 1) if collision else (base, 0)
        while key in used:
            suffix += 1
            key = f'{base}-{suffix}'
        used.add(key)
        candidate['key'] = key
        sources = '; '.join(sorted({s['provider'] for s in candidate['sources']}))
        review = 'Unreviewed candidate from ' + sources
        if candidate.get('key_needs_review'):
            review += '; placeholder key: author/title could not be transliterated'
        if candidate.get('possible_duplicates'):
            review += '; compare existing ' + ', '.join(candidate['possible_duplicates'])
        if candidate.get('source_id'):
            review += '; source: ' + candidate['source_id']
        comment = review.replace('{', '(').replace('}', ')')
        blocks.append('@Comment{' + comment + '}\n@' + candidate['kind'] + '{' + key + ',\n' +
                      ''.join(f'  {name:<12} = {{{bib_value(name, value)}}},\n' for name, value in fields.items()) + '}\n')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(blocks), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bib', type=Path, default=Path('data/tms.bib'))
    parser.add_argument('--terms', type=Path, default=Path('data/search-terms.csv'))
    parser.add_argument('--query', action='append', help='search a phrase instead of the CSV; repeatable')
    parser.add_argument('--include-related', action='store_true')
    parser.add_argument('--providers', nargs='+', choices=PROVIDERS,
                        default=['semantic-scholar', 'openalex'])
    parser.add_argument('--cache', type=Path, default=Path('build/search/cache'))
    parser.add_argument('--output', type=Path, default=Path('build/search/candidates.bib'))
    parser.add_argument('--report', type=Path, default=Path('build/search/report.json'))
    parser.add_argument('--ttl-days', type=float, default=30)
    parser.add_argument('--max-pages', type=int, default=10)
    parser.add_argument('--timeout', type=float, default=30)
    parser.add_argument('--delay', type=float, default=1)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--offline', action='store_true', help='use cached responses even when expired; never request the network')
    modes.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.max_pages <= 100 or args.ttl_days < 0 or args.timeout <= 0 or args.delay < 0:
        parser.error('invalid page, cache, timeout or delay setting')
    protected = {args.bib.resolve(), Path('data/tms.bib').resolve(), Path('dist/tms.bib').resolve(), Path('data/bib/tms.bib').resolve()}
    if args.output.resolve() in protected or args.report.resolve() in protected or args.output.resolve() == args.report.resolve():
        parser.error('output and report must be separate review files')
    records, _ = read_bib(args.bib)
    known_dois = {bare_doi(f.get('doi')): key for _, key, f in records if f.get('doi')}
    known_titles = [(fingerprint(plain(f.get('title', ''))), surname(f.get('author', f.get('editor',''))), bare_doi(f.get('doi')), key)
                    for _, key, f in records]
    cache, log, found, by_title, by_doi, excluded = Cache(args), [], {}, {}, {}, []
    terms = queries(args)
    if not terms:
        parser.error('no search terms')
    for provider in args.providers:
        for candidate, provenance in search(provider, terms, cache, args, log):
            fields = candidate['fields']
            title, doi = fingerprint(fields.get('title')), bare_doi(fields.get('doi'))
            author = surname(fields.get('author', ''))
            if not title:
                continue
            matched = [key for old, family, old_doi, key in known_titles if old == title and family and family == author
                       and not (doi and old_doi and doi != old_doi)]
            if doi in known_dois or matched:
                excluded.append(dict(title=fields.get('title'), doi=doi, keys=[known_dois[doi]] if doi in known_dois else matched, source=provenance))
                continue
            # Near matches stay visible: preprints, editions and replies can
            # resemble existing entries without being the same publication.
            candidate['possible_duplicates'] = [key for old, _, _, key in known_titles
                                                 if SequenceMatcher(None, old, title).ratio() >= .9]
            title_id = (title, author, fields.get('year'))
            identity = by_doi.get(doi, doi or title_id)
            # Merge records with and without a DOI, but keep distinct DOIs
            # separate: they can identify different editions or versions.
            if doi not in by_doi:
                for previous in by_title.get(title_id, []):
                    previous_doi = bare_doi(found[previous]['fields'].get('doi'))
                    if not (doi and previous_doi and doi != previous_doi):
                        identity = previous
                        break
            if identity in found:
                found[identity]['sources'].append(provenance)
                for name, value in fields.items():
                    found[identity]['fields'].setdefault(name, value)
                if not found[identity]['abstract']:
                    found[identity]['abstract'] = candidate['abstract']
            else:
                candidate['sources'] = [provenance]
                found[identity] = candidate
            if identity not in by_title.setdefault(title_id, []):
                by_title[title_id].append(identity)
            if doi:
                by_doi[doi] = identity
    candidates = sorted(found.values(), key=lambda row: (row['fields'].get('author', '').casefold(), row['fields']['title']))
    write_candidates(args.output, candidates, (key for _, key, _ in records))
    incomplete = any(not job['complete'] for job in log)
    report = dict(checked_at=datetime.now(timezone.utc).isoformat(), offline=args.offline,
                  source=str(args.bib), source_sha256=hashlib.sha256(args.bib.read_bytes()).hexdigest(),
                  network_requests=cache.requests, cache_hits=cache.hits, requests=cache.used,
                  searches=log, complete=not incomplete, candidates=candidates, excluded=excluded)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{len(candidates)} candidates; {cache.requests} requests; {cache.hits} cache hits. {args.output}')
    return 2 if incomplete else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(f'Search failed: {error}')

# Finding missing publications

Run from the repository root. The prototype uses Python 3.8+, Biber and `curl`;
Python imports come from the standard library and `scripts/lib/`.

```sh
python3 scripts/search-literature.py
python3 scripts/search-literature.py --include-related --max-pages 60
python3 scripts/search-literature.py --providers crossref --query truthmaker --query truthmaking --max-pages 1 --output build/search/crossref.bib --report build/search/crossref.json
```

The default run searches Semantic Scholar and OpenAlex. Crossref is a separate
pass because it ranks title words rather than matching quoted phrases. Searching
`truthmaker` and `truthmaking` avoids repeating a broad title search for every
phrase variant. Add explicit `--query` arguments for further Crossref searches.

| File | Contents |
| --- | --- |
| `data/search-terms.csv` | Search phrases, scope and optional context term |
| `build/search/cache/` | Successful API responses, keyed by request URL |
| `build/search/candidates.bib` | Potential additions, with provisional keys |
| `build/search/report.json` | Queries, counts, cache dates, errors, excluded matches and candidate metadata |

`core` terms target truthmaker semantics directly. `related` terms widen the
search and require more screening. `context` adds a required term to disambiguate
phrases such as “exact verification”. A search hit is not an inclusion decision.

## Requests and caching

Responses are reused for 30 days. Change this with `--ttl-days`; use `--refresh`
to repeat requests. `--offline` replays saved responses, including expired ones,
and fails if a required response is absent. It does not establish current
coverage or replace live DOI checks.

```sh
python3 scripts/search-literature.py --include-related --max-pages 60 --offline
```

Requests run sequentially with a one-second pause. The script stops querying a
provider after an HTTP, connection or decoding error. Successful pages remain
cached; the next run can resume using them. Nothing is installed or scheduled.
`make clean` removes `build/`, including the cache; use `--cache /path/to/cache`
if searches should survive cleaning.

Exit status `0` means all pages of the selected queries were retrieved; `2`
means a search failed or reached the page limit. Invalid command-line arguments
also return `2`; file and bibliography errors return `1`.
The default limit is ten pages per query. The report gives both retrieved and
reported totals. Completing these queries does not establish completeness of
the bibliography or of an index.

Optional API credentials are read from `SEMANTIC_SCHOLAR_API_KEY` and
`OPENALEX_API_KEY`. They are omitted from cache files and reports. Public access
worked for this review; service quotas and access rules can change.

## What each database searches

- [Semantic Scholar bulk search](https://api.semanticscholar.org/api-docs/graphs)
  searches titles and abstracts. The script combines phrases with `|` and
  contextual terms with `+`, then follows continuation tokens.
- [OpenAlex search](https://help.openalex.org/api/searching/) can also match
  available full text and keywords. It can therefore find a paper that merely
  cites truthmaker semantics. The script uses basic page pagination, with 100
  records per page and a maximum of 100 pages. See its
  [paging](https://help.openalex.org/api/paging/) and
  [authentication](https://help.openalex.org/api/authentication/) documentation.
- [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api)
  searches deposited title metadata with `query.title` and follows cursors.
  It is useful for metadata checks but cannot replace abstract or full-text
  searches. Not all DOIs are registered with Crossref.

The script does not scrape Google Scholar or automate Scopus, Web of Science,
PhilPapers or Connected Papers. Search those interfaces separately when access
permits. Their query syntax and access conditions differ.

## Reviewing candidates

An existing DOI match is excluded. A normalized title and first-author match
is also excluded unless both records have different DOIs. Normalization removes
case, accents and punctuation. Near title matches remain visible with the
existing keys to compare. Records from different providers are combined where
their DOI or title, first author and year match; different DOIs stay separate.
These rules can miss translated titles, changed titles and publication dates.

Check the primary publication or repository before copying an entry:

1. Does it discuss the semantics, including a criticism, or merely cite it?
2. Is it published or accepted, in English, and a distinct work?
3. Are the author list, year, title and venue correct? Indexes sometimes list
   supervisors as authors or mistake a chapter for a book.
4. Is it a preprint of something already listed, or a chapter in an authored
   book already represented? Prefer the published version; avoid counting the
   same contribution twice.
5. Complete the fields, verify the provisional key, and assign keywords.

The candidate file deliberately omits inclusion and DOI exception flags.
A missing DOI still needs investigation before any `no-doi` decision.
The script refuses to overwrite the maintained bibliography, its export or
its legacy copy. It may overwrite its own review output on the next run.

# Bibliography checks

Each check has a `scripts/test-<name>.py` script and a matching
`make test:<name>` target. Run `make test`, `make tests` or `make test:all` for
all checks. `test-all.py` runs the targets in order and shows progress.
Failures do not stop the remaining checks from running.

Results use green ✓ marks for success and red ✗ marks for failure. DOI checks
show a progress bar as requests finish. Redirected output uses plain symbols
and periodic progress lines. Set `NO_COLOR=1` to disable terminal colors.

| Target | Script | Checks |
| --- | --- | --- |
| `test:bibtex` | `test-bibtex.py` | Classic BibTeX syntax and Biber's BibLaTeX data model |
| `test:lint` | `test-lint.py` | Duplicate keys, fields, DOIs and publications; empty values and placeholders |
| `test:keywords` | `test-keywords.py` | Nonempty keyword lists |
| `test:keys` | `test-keys.py` | Citation-key naming rules |
| `test:spelling` | `test-spelling.py` | Titles, journal/book names and keywords |
| `test:templates` | `test-templates.py` | Required fields and entry types from the templates |
| `test:doi-presence` | `test-doi-presence.py` | DOI present, or its absence explicitly confirmed |
| `test:doi` | `test-doi.py` | Registered title/first author; separate website-access report |

For example, run `make test:lint` or `python3 scripts/test-lint.py data/tms.bib`.
To check another bibliography, pass its path to a script or set
`BIB_FILE=/path/to/file.bib` with Make.

The scripts use Python 3.8+ and its standard library. BibTeX checks source
syntax; Biber checks the data model and decodes TeX accents for the text checks.
Shared helpers live in `lib/`.
DOI requests use `curl`; Pandoc reads the bibliography into JSON for comparison.
The scripts never edit the bibliography.

Spelling uses `/usr/share/dict/words`. Set `WORDLIST=/path/to/words` to use
another UTF-8 English word list. Add reviewed technical terms or published
spellings to `spelling-allowlist.txt`. Names, identifiers and URLs are excluded;
this check cannot detect every typo or grammar error.

Duplicate publications are matched by surname, title and year. Differences in
case, punctuation and accents are ignored. Template checks allow BibLaTeX
aliases and omit the date requirement for `inpress` or `forthcoming` entries.
Biber warnings fail except for that specific missing-date warning.

# DOI checks

`make test:doi` makes fresh requests on every run and requires internet access.
It checks DOI presence, then makes two requests for each DOI:

1. A request for the publisher's web page, following the DOI's redirects.
2. A request for JSON metadata through
   [DOI content negotiation](https://www.crossref.org/documentation/retrieve-metadata/content-negotiation/),
   with a Crossref API fallback.

The second request goes to the registry's metadata service. It can succeed even
when the publisher blocks the first request. A publisher's 403 response therefore
does not prevent the title and author from matching.

The test result comes from comparing the registered title and first author's
surname with the bibliography. Separately supplied subtitles are included unless
already part of the title. Case, punctuation, markup and accents are ignored.
Publication years are not compared because online and issue dates can differ.
A match checks these fields; it does not verify every bibliographic detail.

| Result | Meaning |
| --- | --- |
| `PASS` | Registry title and first author matched |
| `REVIEWED` | Title matched and a documented author exception was used |
| `FAIL` | Missing/malformed/unregistered DOI or metadata mismatch |
| `INCOMPLETE` | Registry metadata could not be retrieved |
| `SKIP` | The entry is explicitly marked as having no DOI |

The report is `build/tests/doi-report.tsv`. `bib_` columns contain your data;
`registry_` columns contain the registry's data and HTTP response. Website access
has separate `landing_` columns: `OK`, `BLOCKED` (401/403/429 after a redirect),
`BROKEN` (404/410), or `UNAVAILABLE`. These are informational and do not change a
metadata match into a warning or failure. Both request URLs and HTTP codes are
recorded, along with the UTC check time.

The DOI script exits 1 for failures, 2 for incomplete checks and 0 otherwise.
If the connection check fails, it exits without reusing an old report. Four
workers make requests with a 20-second timeout; change it with
`make test:doi DOI_FLAGS='--timeout 30'`.

## DOI exceptions

Use a separate comment block before the entry, naming its citation key. Each
block contains the key, flag and reason, separated by semicolons:

```bibtex
@Comment{doi-check: TMS:ANGAET; no-doi; absence confirmed by maintainer.}
@Comment{doi-check: TMS:SENTSA; skip-author; registry has SEND?AK; publisher confirms Sendłak.}
```

`no-doi` skips the live test only when no DOI is present. A missing DOI without
this flag fails, as does a DOI combined with `no-doi`.

`skip-author` skips only an author mismatch. The DOI and title are still
checked. `TMS:SENTSA` uses this flag because mEDRA returns `SEND?AK` for
Sendłak; the bibliography's spelling is correct.

Keep these blocks outside entries. The key determines which entry they apply
to, even after reordering; a comment naming a nonexistent key fails the check.
They add no bibliographic fields or printed notes. Classic BibTeX does not
accept `%` comments between fields inside an entry.

## Literature searches

`search-literature.py` searches public bibliographic APIs and caches responses.
It writes candidates to a separate BibTeX file for review. See
[searching.md](searching.md) for commands, matching rules and coverage limits.
It is independent of the bibliography tests and runs only when requested.

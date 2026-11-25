# 📖 tms.bib: A bibliography of truthmaker semantics

This bibliography aims to include every publication on truthmaker semantics
that meets the criteria below. It covers logic, philosophy and linguistics;
other disciplines are welcome too. The bibliography is a work in progress,
and we welcome submissions and corrections.

Browse the [publications page](https://truthmakersemantics.github.io/publications/)
or use the [BibLaTeX database](data/tms.bib). The project also builds a PDF
bibliography and BibLaTeX, YAML and JSON exports.

## Inclusion

An entry should be:

1. Published or accepted for publication, for example in a peer-reviewed
   journal, as a book with a reputable publisher, or as a thesis in a university
   repository.
2. In English.
3. About truthmaker semantics or its uses in logic, philosophy or linguistics.

The third criterion defines the topic. Work on truthmaker metaphysics belongs
here when it also concerns truthmaker semantics. Borderline cases require
editorial judgment; we aim to be inclusive.

## How the bibliography is compiled

We have searched [Google Scholar](https://scholar.google.com/),
[Semantic Scholar](https://www.semanticscholar.org/),
[Connected Papers](https://www.connectedpapers.com/),
[Scopus](https://www.scopus.com/) and
[Web of Science](https://www.webofknowledge.com/) using the terms in
[data/search-terms.csv](data/search-terms.csv). We also follow references and
suggestions from researchers.

We assess relevance from the content of each work. A typical indication of
exact truthmaker semantics is a clause for conjunction using fusions.
A more systematic search and update process remains to be developed.

## Subject classifications

Entries use `keywords` to record disciplines, subdisciplines and core issues.

| Discipline | Subdisciplines |
| --- | --- |
| Philosophy | Philosophy of language, mind and science; metaphysics; epistemology |
| Logic | Modal, conditional, relevant, deontic, epistemic and hyperintensional logic |
| Linguistics | Subdisciplines remain to be defined; contributions are welcome |

Core issues include exact, inexact and loose truthmakers; semantic equivalence;
analytic containment; content; probabilities; and metaphysical grounding.
Keep the vocabulary small enough to be useful.

## Contributing

Edit [data/tms.bib](data/tms.bib). Copy an example from
[templates/templates.bib](templates/templates.bib) and follow the
[entry guide](templates/README.md) and [citation-key rules](templates/citation-keys.md).
Include known publication details and keywords. Use `eid` for article numbers
and `pages` for pagination.

Include a bare DOI where one exists. If you have checked that a publication has
no DOI, record that decision in a separate comment block naming its citation
key. The templates show these comments; the
[DOI check documentation](scripts/README.md#doi-exceptions) explains the flags.

Run `make test` after editing and `make all` to rebuild the deliverables.
Checks report problems without editing the bibliography.

## Checks and builds

| Command | Result |
| --- | --- |
| `make test` or `make test:all` | Run every check, continuing after failures |
| `make test:doi` | Compare live DOI registry metadata with the bibliography |
| `make bib` | Export `dist/tms.bib` |
| `make yaml` | Export `dist/tms.yaml` |
| `make json` | Export `dist/tms.json` |
| `make plots` | Build `dist/figures/tms-frequency.pdf` |
| `make pdf` | Build `dist/tms-bibliography.pdf` |
| `make all` | Build all exports, the plot and the PDF |
| `make clean` | Remove generated deliverables and temporary build files |

Each check has its own `make test:<name>` target; see
[scripts/README.md](scripts/README.md). DOI checks need internet access. Their
result concerns the registered title and first author; publisher website access
is recorded separately.

Builds use Python 3.8+, Pandoc, pdfLaTeX and Biber. The TeX installation needs
`biblatex-chicago`, Latin Modern, PGFPlots and `standalone`. Checks also use
BibTeX, `curl` and an English word list. Python scripts use the standard library.
Override tool paths with Make variables, for example
`make all PYTHON=/path/to/python`.

The PDF uses Chicago author-date style and includes citation keys, links, a
publication count and an annual frequency plot. The plot reads the JSON export
and counts publications by their recorded year. Undated entries count toward
the total but are omitted from the plot; pale bars mark the current year and
later dates. YAML and JSON use CSL interchange formats; no CSL style file is
required.

## Files

```text
data/           Maintained bibliography, search terms and citation-key renames
templates/      Entry examples and editing instructions
latex/          PDF and plot sources
scripts/        Build and check scripts; shared helpers in lib/
dist/           Generated deliverables
build/          Temporary files and the DOI report
```

The website is the primary publication. `data/bib/tms.bib` remains as a legacy
snapshot during its migration to `dist/tms.bib`. Builds leave the legacy file
unchanged. The export `dist/tms.bib` is tracked for the website; other generated
files are ignored. `make all` builds the deliverables without running tests.

## Licensing

The bibliographic data is released under [CC0](https://creativecommons.org/publicdomain/zero/1.0/);
see [data/LICENSE](data/LICENSE). Scripts use the [MIT license](scripts/LICENSE).
Everything else is covered by CC-BY 4.0.

## Acknowledgements

Special thanks to Fritz Hurne for compiling an initial list of publications.

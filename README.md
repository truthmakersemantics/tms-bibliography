# 📖 tms.bib: A bibliography of truthmaker semantics

This bibliography aims to include every publication on truthmaker semantics
that meets the criteria below. It covers logic, philosophy and linguistics;
other disciplines are welcome too. The bibliography is a work in progress,
and we welcome submissions and corrections.

Browse the [publications page](https://truthmakersemantics.github.io/publications/)
or use the [BibLaTeX database](data/tms.bib). The project also builds a PDF
bibliography and BibLaTeX, YAML and JSON exports.

## Inclusion

To qualify, a work should:

1. Be published or accepted for publication, for example in a peer-reviewed
   journal, as a book with a reputable publisher, or as a thesis in a university
   repository.
2. Be in English.
3. Include a discussion of truthmaker semantics: its foundations, formal
   properties, applications, comparisons with other approaches, or criticisms.

We aim for comprehensive coverage of exact truthmaker semantics and inclusive
coverage of directly related approaches, including inexact truthmaking and
historical versions of the semantics. A work need not endorse truthmaker
semantics to qualify. Earlier work may qualify without using the current name.
Work on truthmaker metaphysics, grounding, relevance or hyperintensionality
belongs here when it discusses the semantics. A citation or shared terminology
alone is not enough. Borderline cases require editorial judgment.

## How the bibliography is compiled

Search sources include [Google Scholar](https://scholar.google.com/),
[Semantic Scholar](https://www.semanticscholar.org/),
[PhilPapers](https://philpapers.org/browse/truthmaker-semantics),
[OpenAlex](https://openalex.org/), [Crossref](https://search.crossref.org/),
[Connected Papers](https://www.connectedpapers.com/),
[Scopus](https://www.scopus.com/) and
[Web of Science](https://www.webofknowledge.com/). Search vocabulary is in
[data/search-terms.csv](data/search-terms.csv). We also follow references and
suggestions from researchers.

We assess relevance from the content of each work. A typical indication of
exact truthmaker semantics is a clause for conjunction using fusions.
The [cached search prototype](scripts/searching.md) queries public APIs and
writes potential additions to a separate review file. Database results still
need checks for relevance, publication status, metadata and duplicate versions.
An inaccessible index or a capped search is a coverage gap, not a negative result.

## Subject classifications

The PDF shows each entry's `keywords` on a separate line. The color key on the
first page distinguishes disciplines, areas, logics, topics, frameworks and
types of contribution. For example, `logic` names a discipline, `modal logic`
names a logical system and `modality` names a topic.

[data/keywords.csv](data/keywords.csv) lists the labels and their aliases.
Aliases take the color of their preferred label. The PDF preserves the wording
and order of the keywords in each entry. See the
[tagging guide](templates/keywords.md) when choosing keywords.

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
| `make test`, `make tests` or `make test:all` | Run every check, continuing after failures |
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
`biblatex-chicago`, Latin Modern, PGFPlots, `standalone` and `tcolorbox`.
Checks also use BibTeX, `curl` and an English word list. Python scripts use
the standard library. Override tool paths with Make variables, for example
`make all PYTHON=/path/to/python`.

The PDF uses Chicago author-date style and includes citation keys, links,
keywords, a publication count and an annual frequency plot. The plot reads
the JSON export and counts publications by their recorded year. Undated
entries count toward the total but are omitted from the plot. Pale bars mark
the current year and later dates. YAML and JSON use CSL interchange formats.
No CSL style file is required.

## Files

```text
data/           Maintained bibliography, search terms and citation-key renames
templates/      Entry examples and editing instructions
latex/          PDF and plot sources
scripts/        Build and check scripts; shared helpers in lib/
dist/           Generated deliverables
build/          Temporary files and the DOI report
```

The [publications page](https://truthmakersemantics.github.io/publications/)
reads the maintained bibliography directly from [data/tms.bib](data/tms.bib)
on the `main` branch. The [legacy snapshot](data/bib/README.md) remains
available for older links.

`make all` builds the deliverables locally without running tests. Git ignores
`build/` and `dist/`, including the copy of the bibliography in `dist/tms.bib`.

## Licensing

The bibliographic data is released under [CC0](https://creativecommons.org/publicdomain/zero/1.0/);
see [data/LICENSE](data/LICENSE). Scripts use the [MIT license](scripts/LICENSE).
Everything else is covered by CC-BY 4.0.

## Acknowledgements

Special thanks to Fritz Hurne for compiling an initial list of publications.

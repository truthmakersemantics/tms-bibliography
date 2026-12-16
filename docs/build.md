# Building and checking the bibliography

## Requirements

Install Make, Python 3.8 or later, Pandoc, pdfLaTeX and Biber. The TeX
installation needs `biblatex-chicago`, Latin Modern, PGFPlots, `standalone`
and `tcolorbox`. The Python scripts use the standard library. To override
a tool path, set the corresponding Make variable, for example
`make all PYTHON=/path/to/python`.

Checks also use BibTeX, `curl` and an English word list. See the
[check reference](../scripts/README.md) for individual targets and the
`WORDLIST` setting.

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
| `make web` | Build the PDF and `dist/publications.json` for the website |
| `make all` | Build all exports, the plot and the PDF |
| `make clean` | Remove generated deliverables and temporary build files |

Run these commands from the repository root. The checks leave the bibliography
unchanged. `make all` runs the local builds independently of the tests.
The [website export](website.md#website-data) requires `make web` and a full
Git history.

The [DOI check](../scripts/README.md#doi-checks) needs internet access.
It compares the registered title and first author with the entry and reports
publisher website access separately.

## Outputs

The PDF uses Chicago author-date style and includes citation keys, links,
keywords, a publication count and an annual frequency plot. The plot reads
the JSON export and counts publications by their recorded year. Undated
entries count toward the total but are omitted from the plot. Pale bars mark
the current year and later dates. YAML and JSON use CSL interchange formats.
No CSL style file is required.

Git ignores the generated files in `dist/` and `build/`. Edit the source
[data/tms.bib](../data/tms.bib) when correcting an entry.

| Directory | Contents |
| --- | --- |
| [data](../data/) | Maintained bibliography, keywords, search terms and citation-key renames |
| [templates](../templates/) | Entry examples and editing instructions |
| [latex](../latex/) | PDF and plot sources |
| [scripts](../scripts/) | Build and check scripts with shared helpers in `lib/` |
| `dist/` | Generated bibliography, exports and figures |
| `build/` | Temporary files and the DOI report |

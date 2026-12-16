# Adding or updating an entry

Copy one example from [templates.bib](templates.bib) into `data/tms.bib`.
Replace its key using [citation-keys.md](citation-keys.md), fill the placeholders,
and remove unavailable optional fields. Each `% Required type:` comment lists
fields that `make test:templates` checks. Include other details when known.
See the [inclusion criteria and subject classifications](../docs/scope.md)
when deciding which works and keywords to include.

Use `book` for an authored book and `collection` for an edited volume.
For individual contributions, use `inbook`, `incollection` or `inproceedings`,
respectively, for an authored book, an edited collection or conference
proceedings. `proceedings` describes the whole proceedings volume.
An `unpublished` entry must still meet the inclusion criteria; use `article`
when the accepting journal is known.

Write names as `Family, Given`, separated by `and`. Protect proper names and
acronyms with braces in titles. Use `--` in page ranges. For articles, `number`
is the issue, `pages` is pagination, and `eid` is the article number.
Include edition numbers beyond the first and ISBNs when known.

Every entry needs keywords and a bare DOI. If you have checked that no DOI
exists, add a separate comment before the entry, using its citation key, and
provide a URL where available:

```bibtex
@Comment{doi-check: TMS:EXAART; no-doi; checked the publisher or repository.}
```

A registry author error can be recorded with a separate `skip-author` block;
examples of both flags are in [templates.bib](templates.bib). See
[DOI exceptions](../scripts/README.md#doi-exceptions) for their effects.
A missing DOI without a comment fails.

Keep the known publication year for online-first articles and omit issue
details that have not been assigned. For an accepted but undated item, use
`pubstate = {inpress}` and omit the year. Update the record when final details
are available.

Run `make test` and `make all`. See the [build guide](../docs/build.md) for
requirements and the [check reference](../scripts/README.md) for individual tests.

# Keywords

Keywords help readers find publications by subject, approach and type of
contribution. [data/keywords.csv](../data/keywords.csv) defines the vocabulary.
Use labels from its `keyword` column in the `keywords` field, separated by
commas.

The vocabulary has six categories, called facets:

| Facet | Purpose | Examples |
| --- | --- | --- |
| discipline | Broad research domain | philosophy; logic; linguistics |
| area | Established field within a discipline | epistemology; formal semantics |
| logic | Logical system or consequence relation | modal logic; exact entailment |
| topic | Problem, concept or construction studied | subject matter; negation; belief |
| framework | Semantic machinery discussed | exact truthmaking; HYPE; object-based semantics |
| contribution | Kind of work done | application; criticism; metatheory |

Choose one or more discipline tags and at least one contribution tag. Add
the areas and topics central to the work, along with any logics and frameworks
it discusses in detail. Usually five to ten keywords suffice; books may need
more. Order them by facet as shown above, then by their order within each
facet in the CSV.

Check the tags against the publication, particularly for historical work
and comparisons between frameworks. A paper criticizing exact truthmaking
can carry both `exact truthmaking` and `criticism`. Include both a broad tag
and a narrower one when either would help readers find the work, for example
`conditional logic` and `counterfactual logic`.

The `aliases` column records older or alternative labels. Check their meaning
before choosing a replacement. For example, “hyperintensional logic” may
describe several different systems, and “practical philosophy” is broader
than metaethics.

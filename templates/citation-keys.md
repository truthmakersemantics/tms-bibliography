# Citation keys

Use `TMS:` followed by a six-character uppercase base:

1. Take the first three letters of the first author's family name.
2. Append the initials of the first three title words, including words
   such as *a*, *the*, *and* and *of*.

Thus Jago, “Truthmaker Semantics for Relevant Logic”, gives `TMS:JAGTSF`.
These are local PhilPapers-style mnemonics, not guaranteed PhilPapers record IDs.

Conventions for edge cases:

- Ignore LaTeX formatting and braces. Fold accents to ASCII: Krämer → `KRA`,
  Güngör → `GUN`. Treat hyphens/dashes as word separators, but keep apostrophes
  within words: “Ground-Theoretic Equivalence” → `GTE`.
- Use the whole compound family name: Abreu Zavaleta → `ABR`, Berardi Gili →
  `BER`. Omit separate surname particles: van Fraassen → `FRA`, van Benthem →
  `BEN`. An attached prefix stays: deRosset → `DER`.
- For fewer than three title words, fill the remaining positions from the
  final word: “Impossible Worlds” → `IWO`, “Aboutness” → `ABO`.
  If there are still too few letters, pad with `X`; do the same for a family
  name shorter than three letters. Digits in title words count as initials.
- For an editor-only collection or proceedings volume, use the first editor.
- If bases collide, append `-1`, `-2`, etc. The base still has six
  characters. Keep existing valid suffixes stable; for new collisions use the
  smallest available positive suffix. A bare key may coexist with suffixed
  keys. Remove an unnecessary suffix when there is no collision.

Run `make test:keys` to check every entry. The rules are implemented in
`scripts/lib/citation_keys.py`. `data/citation-key-renames.csv` maps previous
keys to their replacements.

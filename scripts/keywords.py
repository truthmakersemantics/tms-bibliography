#!/usr/bin/env python3
"""Generate LaTeX keyword declarations from the vocabulary and its aliases."""

import argparse
import csv
import re
from pathlib import Path


def keyword_facets(path):
    facets = {}
    with path.open(encoding='utf-8', newline='') as source:
        for row in csv.DictReader(source):
            facet = row['facet'].strip()
            for label in [row['keyword'], *row['aliases'].split(';')]:
                label = label.strip()
                if not label:
                    continue
                # The values become literal arguments in the generated TeX.
                if re.search(r'[\\{}%$&#^_~]', label) or not facet.isalpha():
                    raise ValueError(f'Invalid keyword or facet: {label!r}, {facet!r}')
                if facets.setdefault(label, facet) != facet:
                    raise ValueError(f'Conflicting facets for {label!r}')
    return facets


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vocabulary', type=Path)
    for label, facet in keyword_facets(parser.parse_args().vocabulary).items():
        print(rf'\DeclareKeyword{{{label}}}{{{facet}}}')

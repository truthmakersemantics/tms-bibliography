"""The local PhilPapers-style key convention; see templates/citation-keys.md."""

import re
import unicodedata
from collections import defaultdict

from .bibliography import plain


def ascii_text(value):
    value = plain(value).translate(str.maketrans({
        "ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE",
        "œ": "oe", "Œ": "OE", "ß": "ss", "ð": "d", "Ð": "D", "þ": "th", "Þ": "TH",
        "–": "-", "—": "-", "’": "'",
    }))
    return unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()


def key_base(fields):
    # Biber supplies names as "family, given", retaining separate particles.
    person = fields.get("author", fields.get("editor", "")).split(" and ")[0]
    family = ascii_text(person.split(",")[0]).lower().split()
    particles = {"van", "von", "de", "da", "del", "della", "den", "der",
                 "di", "du", "la", "le", "ten", "ter"}
    while len(family) > 1 and family[0] in particles:
        family.pop(0)
    surname = re.sub("[^a-z]", "", "".join(family))
    if not surname:
        raise ValueError("a key needs an author (or editor) family name")
    title = ascii_text(fields.get("title", "")).replace("'", "")
    words = re.findall(r"[A-Za-z0-9]+", title)
    if not words:
        raise ValueError("a key needs a title")
    words = words[:3]
    initials = "".join(word[0] for word in words)
    # One/two-word titles use additional letters of their final word.
    initials = (initials + words[-1][1:] + "XXX")[:3]
    return "TMS:" + (surname + "XXX")[:3].upper() + initials.upper()


def expected_keys(records):
    """Keep valid collision suffixes stable; allocate the smallest free suffix."""
    groups = defaultdict(list)
    for _, key, fields in records:
        groups[key_base(fields)].append(key)
    result = {}
    for base, keys in groups.items():
        if len(keys) == 1:
            result[keys[0]] = base
            continue
        used = set()
        for key in keys:
            if re.fullmatch(re.escape(base) + r"(?:-[1-9][0-9]*)?", key):
                result[key] = key
                used.add(key)
        for key in keys:
            if key in result:
                continue
            candidate, suffix = (f"{base}-1", 1) if used else (base, 0)
            while candidate in used:
                suffix += 1
                candidate = f"{base}-{suffix}"
            result[key] = candidate
            used.add(candidate)
    return result

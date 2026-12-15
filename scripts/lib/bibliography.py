"""Small bibliography helpers; Biber remains the syntax/data-model validator."""

import re
import argparse
import os
import subprocess
import tempfile
import unicodedata
from pathlib import Path

from .test_output import result as test_result


def entries(path, reject_duplicate_fields=False, comments=None):
    """Read fields after Biber validates syntax; do not emulate its data model.

    Biber retains string macros in tool output and silently drops repeated
    fields, so also support literals/macros and inspect the original fields.
    """
    text = Path(path).read_text(encoding="utf-8")
    pos = 0
    macros = {}
    entry_key = None

    def skip():
        nonlocal pos
        while pos < len(text):
            if text[pos].isspace():
                pos += 1
            elif text[pos] == "%":
                if entry_key is not None:
                    raise ValueError(f'{entry_key}: % comments inside entries are not valid BibTeX')
                newline = text.find("\n", pos)
                pos = len(text) if newline < 0 else newline + 1
            else:
                break

    def take(pattern):
        nonlocal pos
        skip()
        match = re.match(pattern, text[pos:])
        if not match:
            raise ValueError(f"{path}: cannot read fields near character {pos}")
        pos += match.end()
        return match

    def literal():
        nonlocal pos
        opener = text[pos]
        closer = {"{": "}", "(": ")", '"': '"'}[opener]
        pos += 1
        start, depth = pos, 0
        while pos < len(text):
            char = text[pos]
            if char == "\\":
                pos += 2
                continue
            if char == closer and depth == 0:
                result = text[start:pos]
                pos += 1
                return result
            if char == ("(" if opener == "(" else "{"):
                depth += 1
            elif char == (")" if opener == "(" else "}"):
                depth -= 1
            pos += 1
        raise ValueError(f"{path}: unclosed literal")

    def value():
        nonlocal pos
        parts = []
        while True:
            skip()
            if pos < len(text) and text[pos] in '{"':
                parts.append(literal())
            else:
                token = take(r"[^\s,#})]+")[0]
                parts.append(macros.get(token.casefold(), token))
            skip()
            if pos >= len(text) or text[pos] != "#":
                return "".join(parts).strip()
            pos += 1

    while pos < len(text):
        skip()
        if pos >= len(text):
            break
        if text[pos] != "@":
            pos += 1
            continue
        kind = take(r"@(\w+)\s*")[1].lower()
        if kind == "comment":
            comment = literal()
            if comments is not None:
                comments.append(comment.strip())
            continue
        closer = "}" if take(r"[({]")[0] == "{" else ")"
        if kind in {"string", "preamble"}:
            name = take(r"([\w:-]+)\s*=\s*")[1] if kind == "string" else None
            content = value()
            if name:
                macros[name.casefold()] = content
            take(r",?\s*" + re.escape(closer))
            continue
        key = take(r"([^,\s]+)\s*,")[1]
        fields = {}
        entry_key = key
        while True:
            skip()
            if pos < len(text) and text[pos] == closer:
                pos += 1
                break
            name = take(r"([\w:+-]+)\s*=\s*")[1].lower()
            if name in fields and reject_duplicate_fields:
                raise ValueError(f"{key}: duplicate field {name}")
            fields[name] = value()
            if pos < len(text) and text[pos] == ",":
                pos += 1
        entry_key = None
        yield kind, key, fields


def plain(value):
    # Biber decodes accents. Strip remaining formatting and protection braces
    # before tokenizing so, for example, {Y}ablo remains a single word.
    value = re.sub(r"\\[a-zA-Z]+\s*", "", value)
    return value.replace("{", "").replace("}", "")


def fingerprint(value):
    value = unicodedata.normalize("NFKD", plain(value).casefold())
    return "".join(char for char in value if char.isalnum())


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('bib', nargs='?', type=Path, default=Path('data/tms.bib'))
    return parser.parse_args()


def read_bib(path, validate=False):
    """Use Biber for syntax, name normalization and TeX accent decoding."""
    with tempfile.TemporaryDirectory(prefix='tms-bib-') as work:
        command = [os.environ.get('BIBER', 'biber'), '--noconf', '--tool',
                   '--output-format=bibtex', '--output-encoding=UTF-8',
                   '--output-fieldcase=lower', '--output-directory', work,
                   '--output-file', 'normalized.bib']
        if validate:
            command.append('--validate-datamodel')
        try:
            result = subprocess.run(command + [str(Path(path).resolve())],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    encoding='utf-8', check=False)
            if result.returncode:
                raise ValueError(result.stdout.strip())
            records = list(entries(Path(work) / 'normalized.bib'))
            if not records:
                raise ValueError('bibliography has no entries')
            return records, result.stdout
        except (OSError, ValueError) as error:
            test_result(False, f'{path}: {error}')
            raise SystemExit(1)


def report(name, problems, count):
    problems = list(problems)
    test_result(not problems, f'{name}: {count} entries')
    for problem in problems:
        print(f'  {problem}')
    return int(bool(problems))

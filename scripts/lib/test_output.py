"""Terminal formatting shared by the bibliography checks."""

import os
import sys


def interactive():
    return sys.stdout.isatty() and os.environ.get('TERM') != 'dumb'


def result(success, message):
    mark = '✓' if success else '✗'
    if interactive() and not os.environ.get('NO_COLOR'):
        color = '32' if success else '31'
        mark = f'\033[{color}m{mark}\033[0m'
    print(f'{mark} {message}', flush=True)


def progress(done, total, label, live=True):
    width = 20
    filled = width * done // total if total else width
    bar = '█' * filled + '░' * (width - filled)
    line = f'[{bar}] {done}/{total} {label}'
    if live and interactive():
        print('\r\033[2K' + line, end='\n' if done == total else '', flush=True)
    elif not live or done in (0, total) or done % max(1, total // 10) == 0:
        # Keep redirected logs readable without a line for every DOI.
        print(line, flush=True)

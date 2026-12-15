#!/usr/bin/env python3
"""Run every bibliography check through Make, continuing after failures."""

import argparse
from pathlib import Path
import subprocess
import sys

from lib.test_output import progress, result

CHECKS = ('bibtex', 'lint', 'keywords', 'keys', 'spelling', 'templates',
          'doi-presence', 'doi')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--make', default='make')
    args = parser.parse_args()
    failed = []
    for index, name in enumerate(CHECKS):
        progress(index, len(CHECKS), f'Running {name}', live=False)
        # Recursive Make preserves command-line tool and bibliography overrides.
        check = subprocess.run([args.make, '--no-print-directory', f'test:{name}'],
                               cwd=Path(__file__).resolve().parents[1], close_fds=False)
        if check.returncode:
            failed.append(name)
    progress(len(CHECKS), len(CHECKS), 'Complete', live=False)
    result(not failed, f'{len(CHECKS) - len(failed)}/{len(CHECKS)} checks passed')
    if failed:
        print('  Failed checks: ' + ', '.join(failed))
    return int(bool(failed))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, KeyboardInterrupt) as error:
        print()
        result(False, f'Tests stopped: {error or "interrupted"}')
        sys.exit(1)

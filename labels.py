from tags import tags

import os
import re
import subprocess
import sys
import time
import tomllib

from datetime import UTC, datetime
from pathlib import Path


# The labels of the image of a version of Python, a line for each, in the place of the ones that it has from the image of
# uv: the ones of OCI, and dev.pyjoyment.package.<name> with the version of each distribution of pyproject.toml:
# python labels.py 3.15

URL = 'https://github.com/pyjoyment/Pyjoyment-Docker-Images'


def labels(python: str, packages: dict[str, str], revision: str, created: str) -> dict[str, str]:
    oci = {
        'created': created,
        'description': 'Pyjoyment and its distributions with Python and uv, to run an application of one script.',
        'licenses': 'Artistic-2.0',
        'revision': revision,
        'source': URL,
        'title': 'Pyjoyment',
        'url': URL,
        'version': tags(python, packages['Pyjoyment'], '')[0],
    }
    return {
        **{f'org.opencontainers.image.{name}': value for name, value in oci.items()},
        'dev.pyjoyment.python': python,
        # The names of PyPI, normalized as PEP 503 says
        **{
            f'dev.pyjoyment.package.{re.sub(r"[-_.]+", "-", name).lower()}': version
            for name, version in packages.items()
        },
    }


def main() -> None:
    root = Path(__file__).parent
    project = tomllib.loads((root / 'pyproject.toml').read_text())['project']
    packages = dict(package.split('==') for package in project['dependencies'])
    revision = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, check=True, text=True)
    # The time of the run, which tag.sh gives an index, so that a job that runs again makes the same one
    epoch = int(os.environ.get('SOURCE_DATE_EPOCH') or time.time())
    created = datetime.fromtimestamp(epoch, UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
    for name, value in labels(sys.argv[1], packages, revision.stdout.strip(), created).items():
        print(f'{name}={value}')


if __name__ == '__main__':
    main()

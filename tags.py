import sys
import tomllib

from pathlib import Path


# The tags of the image of a version of Python in each registry, of the versions of Pyjoyment and of Python, and without
# the one of Python for the Python of mise.toml, and the first of them with the date of the publication, which never
# moves:
# python tags.py 3.15 20261228 ghcr.io/pyjoyment/pyjoyment


def tags(python: str, version: str, default: str) -> list[str]:
    minor = version.rpartition('.')[0]
    name = python if python.startswith('pypy') else f'python{python}'
    names = [f'{version}-{name}', f'{minor}-{name}', name]
    return names + ([version, minor, 'latest'] if python == default else [])


def main() -> None:
    root = Path(__file__).parent
    project = tomllib.loads((root / 'pyproject.toml').read_text())['project']
    version = dict(package.split('==') for package in project['dependencies'])['Pyjoyment']
    default = tomllib.loads((root / 'mise.toml').read_text())['tools']['python'].rpartition('.')[0]
    python, date, *images = sys.argv[1:]
    names = tags(python, version, default)
    for image in images:
        for tag in (f'{names[0]}-{date}', *names):
            print(f'{image}:{tag}')


if __name__ == '__main__':
    main()

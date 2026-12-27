import Pyjo.File

from Pyjo.Test import *

import subprocess
import sys


# The tags of a publication, which are a contract with whoever deploys the image

ROOT = Pyjo.File.curfile().dirname().dirname()


def tags(python):
    command = [sys.executable, str(ROOT.child('tags.py')), python, '20261228', 'ghcr.io/a/b', 'docker.io/a/b']
    done = subprocess.run(command, capture_output=True, check=True, text=True)
    return done.stdout.split()


with subtest('Python that is not the latest'):
    names = [tag.removeprefix('ghcr.io/a/b:') for tag in tags('3.12') if tag.startswith('ghcr.io/')]
    is_ok(len(names), 4, 'right number of tags')
    like_ok(names[0], r'^\d+\.\d+\.\d+-python3\.12-20261228$', 'version, Python and date')
    like_ok(names[1], r'^\d+\.\d+\.\d+-python3\.12$', 'version and Python')
    like_ok(names[2], r'^\d+\.\d+-python3\.12$', 'minor version and Python')
    is_ok(names[3], 'python3.12', 'Python')
    is_deeply_ok([tag.removeprefix('docker.io/a/b:') for tag in tags('3.12')[4:]], names, 'same tags in each registry')

with subtest('PyPy'):
    is_ok(tags('pypy3.12')[3], 'ghcr.io/a/b:pypy3.12', 'no python in the name')

with subtest('Python of mise.toml'):
    names = tags('3.15')
    is_ok(len(names), 14, 'right number of tags')
    ok('ghcr.io/a/b:latest' in names, 'latest')
    is_ok(len([name for name in names if name.endswith('-20261228')]), 2, 'one tag with the date in each registry')

done_testing()

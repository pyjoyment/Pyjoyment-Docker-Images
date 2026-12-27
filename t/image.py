import Pyjo.File
import Pyjo.UserAgent

from Pyjo.Test import *

import json
import os
import re
import subprocess
import time
import tomllib


# The image of TEST_IMAGE, of the platform of TEST_PLATFORM, or of the machine, with the scripts of a temporary
# directory mounted in the place of the ones of a ConfigMap or of a secret

if not (IMAGE := os.environ.get('TEST_IMAGE')):
    plan(skip_all='set TEST_IMAGE to the image, as pyjoyment:3.15, to run this test')

PLATFORM = ['--platform', platform] if (platform := os.environ.get('TEST_PLATFORM')) else []
ROOT = Pyjo.File.curfile().dirname().dirname()

APP = """
from Pyjoyment.Lite import *


@get('/')
def index(c):
    c.render(text=f'{app.mode} {c.req.url.base.port}')


app.start()
"""


def metadata(*packages):
    return f'# /// script\n# requires-python = ">=3.12"\n# dependencies = {json.dumps(packages)}\n# ///\n'


def docker(*args):
    done = subprocess.run(['docker', *args], capture_output=True, check=False, text=True, timeout=120)
    return done.returncode, done.stdout, done.stderr


def run(*args, options=()):
    return docker('run', '--rm', *PLATFORM, '--network', 'none', '-v', f'{tmp}:/app:ro', *options, IMAGE, *args)


tmp = Pyjo.File.tempdir()

# A user of any ID reads the scripts, as the ones of a ConfigMap, where a temporary directory is of its owner only
os.chmod(str(tmp), 0o755)
tmp.child('app.py').spew(metadata('Pyjoyment') + APP)

project = tomllib.loads(str(ROOT.child('pyproject.toml').slurp('UTF-8')))
pins = dict(package.split('==') for package in project['project']['dependencies'])
tmp.child('all.py').spew(metadata(*pins) + APP)

with subtest('Distributions'):
    code = 'import importlib.metadata as m, json, sys; print(json.dumps({n: m.version(n) for n in sys.argv[1:]}))'
    status, out, err = run('python', '-c', code, *pins)
    is_ok(status, 0, 'versions') or diag(err)
    is_deeply_ok(json.loads(out or '{}'), pins, 'distributions of pyproject.toml')

# The labels of labels.py, and none that the image has from the one of uv
with subtest('Labels'):
    status, out, err = docker('image', 'inspect', IMAGE, '--format', '{{json .Config.Labels}}')
    is_ok(status, 0, 'labels') or diag(err)
    labels = json.loads(out) or {}
    prefix = 'dev.pyjoyment.package.'
    packages = {name.removeprefix(prefix): version for name, version in labels.items() if name.startswith(prefix)}
    is_deeply_ok(packages, {name.lower(): version for name, version in pins.items()}, 'distributions')
    is_ok(labels.get('org.opencontainers.image.title'), 'Pyjoyment', 'title')
    unlike_ok(json.dumps(labels), 'astral', 'no labels of the image of uv')
    if expected := os.environ.get('TEST_PYTHON'):
        is_ok(labels.get('dev.pyjoyment.python'), expected, 'Python of the build')

# The Python of the tag, as 3.15, 3.15t or pypy3.12, which UV_PYTHON has, and not CPython that uv takes by default
tmp.child('python.py').spew(
    metadata()
    + """
import os
import sys
import sysconfig

name = 'pypy' if sys.implementation.name == 'pypy' else ''
build = 't' if sysconfig.get_config_var('Py_GIL_DISABLED') else ''
print(f'{name}{sys.version_info.major}.{sys.version_info.minor}{build} {os.environ["UV_PYTHON"]}')
"""
)

with subtest('Python'):
    for command in (('python', 'python.py'), ('uv', 'run', '--offline', '--script', 'python.py')):
        status, out, err = run(*command)
        python, _, tag = out.strip().partition(' ')
        ok(python and python == tag, f'{tag} of {command[0]}') or diag(out, err)
    if expected := os.environ.get('TEST_PYTHON'):
        is_ok(tag, expected, 'Python of the build')

# The package with its __main__.py, which the command runs in the place of a script, in a directory of its own
package = tmp.child('package')
os.makedirs(str(package.child('app')))
package.child('app', '__init__.py').spew('')
package.child('app', '__main__.py').spew(APP)


for name, directory in (('app.py', tmp), ('package app', package)):
    with subtest(f'Command of the image, {name}'):
        # The environment of Cloud Run, which sets PORT, and the script that it mounts
        status, out, err = docker(
            'run', '-d', *PLATFORM, '-v', f'{directory}:/app:ro', '-e', 'PORT=8080', '-p', '127.0.0.1::8080', IMAGE
        )  # fmt: skip
        is_ok(status, 0, 'started') or diag(err)
        container = out.strip()
        try:
            address = docker('port', container, '8080')[1].split('\n')[0]
            ua = Pyjo.UserAgent.new(max_connections=0)
            deadline = time.monotonic() + 60
            while (tx := ua.get(f'http://{address}/')).error and time.monotonic() < deadline:
                time.sleep(0.2)
            like_ok(tx.res.text, r'^production \d+$', f'{name} on PORT, in the operating mode production')
            docker('stop', '--time', '20', container)
            is_ok(
                docker('inspect', '-f', '{{.State.ExitCode}}', container)[1].strip(), '0', 'stopped gracefully of TERM'
            )
        finally:
            docker('rm', '-f', container)

# The scripts with the inline metadata of PEP 723 without the network, with the index of the cache, which is stale
# after ten minutes, so with --offline
with subtest('Cache of uv'):
    for user in ('0', '1000'):
        options = ('--user', user, '-e', 'PYJO_LOG_LEVEL=fatal')
        for script in ('app.py', 'all.py'):
            status, out, err = run('uv', 'run', '--offline', '--script', script, 'get', '/', options=options)
            like_ok(out, r'^production ', f'uv run of {script}, user {user}') or diag(err)

    # The command of the overlay "dev" of "generate kubernetes", with an environment on a volume of its own
    options = ('--tmpfs', '/uv:exec', '-e', 'VIRTUAL_ENV=/uv/venv', '-e', 'PYJO_MODE=development')
    sync = 'uv venv --allow-existing /uv/venv && uv sync --offline --script all.py --active'
    command = f'{sync} && exec /uv/venv/bin/python all.py get /'
    status, out, err = run('sh', '-c', command, options=(*options, '-e', 'PYJO_LOG_LEVEL=fatal'))
    like_ok(out, r'^development ', 'command of generate kubernetes') or diag(err)
    unlike_ok(err, re.compile('warning', re.I), 'no warnings of uv')

done_testing()

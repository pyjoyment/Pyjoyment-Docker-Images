import Pyjo.File
import Pyjo.UserAgent

from Pyjo.Test import *
from Pyjoyment.Lite import *

import re
import sys


# The overview on Docker Hub, whose API is an application of the test, which the user agent requests without a server of
# its own

ROOT = Pyjo.File.curfile().dirname().dirname()

# Before the directory of this script, which has its name
sys.path.insert(0, str(ROOT))

import overview  # noqa: E402


overviews = {}


@post('/v2/auth/token')
def token(c):
    if c.req.json() != {'identifier': 'someone', 'secret': 'dckr_pat_1'}:
        return c.render(json={'detail': 'incorrect authentication credentials'}, status=401)
    c.render(json={'access_token': 'jwt'})


@patch('/v2/repositories/<account>/<image>')
def repository(c):
    if c.req.headers.authorization != 'Bearer jwt':
        return c.render(json={'detail': 'access denied'}, status=403)
    overviews[f'{c.param("account")}/{c.param("image")}'] = c.req.json()
    c.render(json={})


app.log.level = 'fatal'
ua = Pyjo.UserAgent.new()
ua.server.app = app

with subtest('Update'):
    overview.update(ua, '', 'someone/image', 'dckr_pat_1', '# Zażółć')
    is_deeply_ok(overviews, {'someone/image': {'full_description': '# Zażółć'}}, 'only the overview')

with subtest('Token that is not valid'):
    overviews.clear()
    throws_ok(
        lambda: overview.update(ua, '', 'someone/image', 'dckr_pat_2', '#'), re.compile('401 Unauthorized'), 'error'
    )
    is_deeply_ok(overviews, {}, 'nothing changed')

with subtest('Repository that does not exist'):
    throws_ok(lambda: overview.update(ua, '', 'someone/a/b', 'dckr_pat_1', '#'), re.compile('404 Not Found'), 'error')

with subtest('README.md on Docker Hub'):
    readme = ROOT.child('README.md').slurp('UTF-8')
    cmp_ok(len(readme.encode()), '<=', 25_000, 'within the limit')
    is_deeply_ok(re.findall(r'\]\((?!https?://|#)[^)]*\)', readme), [], 'no relative links')

done_testing()

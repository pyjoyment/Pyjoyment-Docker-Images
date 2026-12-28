import Pyjo.File
import Pyjo.UserAgent

import os
import sys


# README.md as the overview of a repository of Docker Hub, with the access token of its account:
# DOCKERHUB_OVERVIEW_TOKEN=... python overview.py pyjoyment/pyjoyment


def request(ua, method, url, headers=None, **body):
    res = ua.start(ua.build_tx(method, url, headers or {}, **body)).result
    if not res.is_success:
        # The body tells the reason, and has none of the secrets
        raise RuntimeError(f'{method} {url}: {res.code} {res.message}: {res.text[:200]}')
    return res


def update(ua, hub, repository, secret, text):
    account = repository.partition('/')[0]
    login = request(ua, 'POST', f'{hub}/v2/auth/token', json={'identifier': account, 'secret': secret})
    headers = {'Authorization': f'Bearer {login.json("/access_token")}'}
    request(ua, 'PATCH', f'{hub}/v2/repositories/{repository}', headers, json={'full_description': text})


def main():
    ua = Pyjo.UserAgent.new(connect_timeout=10, request_timeout=30)
    readme = Pyjo.File.curfile().sibling('README.md').slurp('UTF-8')
    update(ua, 'https://hub.docker.com', sys.argv[1], os.environ['DOCKERHUB_OVERVIEW_TOKEN'], readme)


if __name__ == '__main__':
    main()

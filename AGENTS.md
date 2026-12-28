# Agent Guide: Pyjoyment-Docker-Images

## Overview

The repository builds the public container image of Pyjoyment and publishes it
to GitHub Container Registry and Docker Hub. It is not a distribution: it
installs nothing of its own. The conventions are those of Pyjoyment: read its
`AGENTS.md` in the checkout next to this one, `../Pyjoyment/AGENTS.md`.

## The Image

The image has two ways to run a script, which share their files:

- the environment `/opt/pyjoyment/venv`, first on `PATH`, which the default
  command and Cloud Run take: the start needs neither uv nor PyPI, but the
  script has the distributions of the image only, whatever its inline metadata
  says;
- the cache of uv, `/opt/pyjoyment/cache`, which `uv run --script` and
  `uv sync --script` take, as in the overlay `dev` of `generate kubernetes`: the
  dependencies are those of the script, and uv downloads what the cache has
  not.

The default command is `python -m app prefork`, not `python app.py prefork`:
`isatty` of the file of a secret that Cloud Run mounts is true, so Python runs
such a script as an interactive session, where the first empty line ends a
function, an error does not end the script, and `__file__` is not defined, while
`-m` imports the module. The prompts `>>>` in the log of the service tell of it.
A bucket of Cloud Storage has no such files. `-m app` takes a package `app` in
the place of `app.py` when there are both, as an import does.

One `RUN` makes both, as the environment has hard links to the files of the
cache, and a layer keeps the hard links of its own files only. `chmod` of such
a file changes both, so the cache is made writable, for a pod with
`runAsUser`, except for the files with more than one link. `UV_LINK_MODE=copy`
comes after it: an environment on a volume cannot have hard links to the cache,
and uv warns of each one.

`uv sync --locked` reads no index, so `uv pip compile` puts the one of the
distributions in the cache. The index is fresh for ten minutes, as PyPI says,
so uv asks PyPI again for a script without a lock, and takes a newer version of
Pyjoyment than the one of the image. Without the network, such a
script fails once the index is stale, unless `UV_OFFLINE` is set, which takes the
stale one. A script with a lock needs no index.

The base is the image of uv with the Python of Docker. uv has no such image for
the free-threaded build and for PyPy, so uv installs them on its image without
Python, in the versions that it knows, which a bump of uv moves. `PYTHON` tells
which one, as uv names it: `3.15`, `3.15t` or `pypy3.12`, and what it has next
to the number names the stage of the base. `UV_PYTHON` keeps uv on the Python
of the image: it takes the free-threaded build and PyPy only when it is asked
for them, and would download CPython.

`PYJO_MODE` and `PORT` are those of the image of `generate dockerfile`. The
image runs as root, as the images of Python and uv, so that `uv pip install` of
an image of its own works; a user of any ID can run it.

The distributions are the pure Python ones that depend on Pyjoyment only, so
that the image is the same for both architectures but for its base.
`pyproject.toml` names their exact versions, with `==`, so that a new one comes
with its pull request of Renovate only, and not with a lock file maintenance,
which merges itself. The same pull request bumps the version of Pyjoyment in the
tags of `README.md`, by rules of `.renovaterc.json`, so a tag there is written
as `0.7.1-python3.15` or `0.7`, and the date of a tag as `YYYYMMDD`, which no
rule knows.

## Tags

`tags.py` gives the tags of a version of Python: the version of Pyjoyment is
the one of `pyproject.toml`, and the tags without a version of Python are those
of the Python of `mise.toml`, so a bump of its minor version moves `latest`, and
the matrix of the workflow has to have it. The tags are a contract, and they
move: an image of the same tag is built again for a newer uv, whose base image
has the fixes of Debian and Python. A version of Pyjoyment that is not the
latest gets no new images.

The one tag that never moves ends with the date of the publication, the day of
the run of the workflow in UTC. It is for a deployment behind a cache of the
registry, where a tag that moves gives the previous image without an error.
`tag.sh` fails before it moves any tag when the date has other images already,
so a second publication of a day takes another date, a later one, in the input
`date` of the workflow:

```sh
gh workflow run image.yaml -f mode=publish -f date=20261229
```

A job `tag` that failed can run again with the same date: its images are the
same, and the annotation of the time is the one of the run, in
`SOURCE_DATE_EPOCH`, so the index has the same digest.

## Labels

`labels.py` gives the labels of the image, as the ones of OCI that it has
otherwise are those of the image of uv, its title, its license and its version.
`dev.pyjoyment.package.<name>` has the version of each distribution of
`pyproject.toml`, and `dev.pyjoyment.python` the version of Python of the tag,
so that whoever has the image in a registry knows what it has without running
it. They are options of the build, not `LABEL` of the `Dockerfile`, which cannot
read a file. `tag.sh` gives the same to the index of both architectures as its
annotations, as a registry takes the description of an image from there.

## Registries

- GitHub Container Registry takes the token of the workflow. The package is
  private when it is pushed for the first time, and is made public by hand.
- Docker Hub takes `DOCKERHUB_TOKEN`, a secret of the environment `publishing`,
  an access token of the account `pyjoyment` that writes to its repositories,
  with the permission Read & Write. It is there for `mirror.gcr.io`, which
  serves the public images of Docker Hub without its rate limit, and which the
  nodes of GKE ask first. Google promises only the images that are pulled often
  there, although it serves the others too, so the documentation names
  `mirror.gcr.io` as an alternative and never as the only place.

`overview.py` makes `README.md` the overview of the image on Docker Hub, as the
last job of a publication, `overview`, so that the versions of its tags are the
ones that are there. It is a script of Pyjoyment, whose test runs it against an
application in the place of the API of Docker Hub. The request that changes an
overview is not in the documentation of that API, which can change it: the job
fails then, after the images are published. It takes a token of its own,
`DOCKERHUB_OVERVIEW_TOKEN`, a secret of the same environment, with the permission
Read, Write, Delete, as only that one manages a repository, so that the jobs that
push the images have no token that deletes them. Docker Hub takes 25,000 bytes and
resolves no link relative to the repository, which the test checks, so the links
of `README.md` are absolute. A change of `README.md` alone gets there with the
next publication.

AWS has no such mirror: `public.ecr.aws/docker` has the official images of
Docker Hub only, and a pull through cache of Amazon ECR, a rule of the account
of the user, needs their credentials of Docker Hub or of GitHub.

Cloud Run takes the public images of both registries through caches of Google,
`mirror.gcr.io` for `docker.io` and `cache.us-docker.pkg.dev` for `ghcr.io` in a
region of the US, which it documents to keep an image for up to an hour. What
`mirror.gcr.io` gives after a publication depends on the tag, as deployments and
requests right after one have shown, not as Google documents it:

- A tag that it has already, as `python3.15`, gives the previous image while its
  entry is fresh. The hour seems to count from the entry, not from the
  publication, as a tag that nobody has pulled lately gives the new image at
  once. An entry that is not fresh can still give the previous image once, while
  the cache fetches the new one.
- A tag or a digest that it does not have, as the tag with the date, seems to
  be fetched from Docker Hub at the first request. That can fail, with the status
  429 for a client of the registry and with `not found` for a revision of Cloud
  Run, also while another client gets the image. It works a few minutes later,
  without the wait of an hour.

The digest from `ghcr.io` works at once. `status.imageDigest` of the revision
tells which image it has: the digest of the image of amd64, not the one of the
index, which the tags have.

## Tests

`t/image.py` runs the image of `TEST_IMAGE`, and skips without it. The
containers have no network, but for the one of the default command, so a
package that the image lacks fails the test instead of coming from PyPI:

```sh
python labels.py 3.15 | sed 's/^/--label=/' | tr '\n' '\0' |
  xargs -0 docker build --build-arg PYTHON=3.15 -t pyjoyment:3.15 .
TEST_IMAGE=pyjoyment:3.15 TEST_PYTHON=3.15 mise exec -- uv run python -m Pyjo.Prove -r t
```

The workflow Image builds and tests the image in a job for each version of
Python and each architecture, on a runner of that architecture, without QEMU.
Its job `Image` makes one report of all of them, as its summary and as a comment
of the pull request, with `.github/scripts/test-report.py` of the checkout of
Pyjoyment, and is the one check to require, whatever the matrix has. The
schedule, once a week, and a dispatch on `main` with the input `mode` set to
`publish` then push it, in the environment `publishing`, from the cache of the
build that the tests ran, with its SBOM and its provenance, by its digest only,
without a tag of an architecture. Once every job has passed, `tag.sh` makes one
image of both architectures of each version of Python with the tags of
`tags.py`, so a version of Python that fails its tests moves no tag at all, and
the workflow attests it in each registry:

```sh
gh attestation verify oci://ghcr.io/pyjoyment/pyjoyment:latest -R pyjoyment/Pyjoyment-Docker-Images
```

The schedule publishes what was merged since the last publication, as a merge
publishes nothing. The image of uv is built with each release of uv only, so the
fixes of Debian and Python come with the bump of uv, and not with a new build on
the same uv. After a release of Pyjoyment, or for a fix of security, a dispatch
does not wait for the schedule.

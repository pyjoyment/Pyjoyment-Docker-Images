[![Home](https://img.shields.io/badge/%F0%9F%8F%A0-Pyjoyment-02a7a0)](https://pyjoyment.dev/)
[![GitHub](https://img.shields.io/github/stars/pyjoyment/Pyjoyment-Docker-Images?style=flat&label=GitHub%20%E2%AD%90&logo=github)](https://github.com/pyjoyment/Pyjoyment-Docker-Images)
[![License](https://img.shields.io/github/license/pyjoyment/Pyjoyment-Docker-Images.svg)](https://github.com/pyjoyment/Pyjoyment-Docker-Images/blob/main/LICENSE)
[![Docker Hub](https://img.shields.io/docker/v/pyjoyment/pyjoyment/latest?logo=docker&logoColor=white&label=Docker%20Hub)](https://hub.docker.com/r/pyjoyment/pyjoyment)
[![Image](https://github.com/pyjoyment/Pyjoyment-Docker-Images/actions/workflows/image.yaml/badge.svg?branch=main)](https://github.com/pyjoyment/Pyjoyment-Docker-Images/actions/workflows/image.yaml)
[![Trunk Check](https://github.com/pyjoyment/Pyjoyment-Docker-Images/actions/workflows/trunk-check.yaml/badge.svg?branch=main)](https://github.com/pyjoyment/Pyjoyment-Docker-Images/actions/workflows/trunk-check.yaml)

# Pyjoyment Docker Images

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/pyjoyment/Pyjoyment/main/Pyjoyment/resources/public/pyjo/logo-white-4x.png">
    <img src="https://raw.githubusercontent.com/pyjoyment/Pyjoyment/main/Pyjoyment/resources/public/pyjo/logo-black-4x.png" alt="Pyjoyment" width="322">
  </picture>
</p>

Public container image of [Pyjoyment](https://pyjoyment.dev/), which runs an
application of one script without an image of its own, and without a download
of Pyjoyment from PyPI:

- in development, as a pod of Kubernetes with the script in a ConfigMap,
- on Google Cloud Run, with the script in a secret.

It has Python, uv, Pyjoyment and its distributions
[Pyjo-AWS](https://github.com/pyjoyment/Pyjo-AWS),
[Pyjo-GCP](https://github.com/pyjoyment/Pyjo-GCP),
[Pyjo-MCP](https://github.com/pyjoyment/Pyjo-MCP),
[Pyjo-OpenTelemetry](https://github.com/pyjoyment/Pyjo-OpenTelemetry) and
[Pyjo-Prometheus](https://github.com/pyjoyment/Pyjo-Prometheus), for x86-64 and
ARM64.

An application of many files or with dependencies of its own in production is
better in an image of its own, which `generate dockerfile` of Pyjoyment writes.

## The image

The same image is in two registries:

- `ghcr.io/pyjoyment/pyjoyment`
- `docker.io/pyjoyment/pyjoyment`, also as `mirror.gcr.io/pyjoyment/pyjoyment`,
  the cache of Docker Hub of Google, which has no rate limit of Docker Hub

| Tag                         | Pyjoyment         | Python       |
| --------------------------- | ----------------- | ------------ |
| `0.7.1-python3.15-YYYYMMDD` | this version      | this version |
| `0.7.1-python3.15`          | this version      | this version |
| `0.7-python3.15`            | the latest of 0.7 | this version |
| `python3.15`                | the latest        | this version |
| `0.7.1-pypy3.12`            | this version      | PyPy         |
| `0.7.1`, `0.7`              | as above          | the latest   |
| `latest`                    | the latest        | the latest   |

The versions of Python are 3.12, 3.13, 3.14, 3.15, `3.15t`, the free-threaded
build, and `pypy3.12`, PyPy, in the place of `python3.12`. On the free-threaded
build, `prethread` runs its workers as threads of one process, which use all the
CPUs:

```sh
docker run --rm -p 3000:3000 -v "$PWD:/app:ro" ghcr.io/pyjoyment/pyjoyment:python3.15t python -m app prethread
```

A tag moves when the image is built again, once a week, with a newer uv, whose
image has the fixes of Debian and Python, or a newer distribution. The tag with
the date of the publication never moves, and neither does a digest.

`mirror.gcr.io`, which GKE and Cloud Run take an image of `docker.io` from, is a
cache. A tag that somebody has pulled through it shortly before a publication can
give the previous image for up to an hour, also a tag of a version, as
`0.7.1-python3.15`. The tag with the date of the publication and the digest are
of one image only: a deployment right after the publication can fail with
`not found`, and works when it is tried again a few minutes later, but it never
gets another image. For the new image at once, take its digest from `ghcr.io`:

```sh
docker buildx imagetools inspect ghcr.io/pyjoyment/pyjoyment:0.7.1-python3.15 --format '{{.Manifest.Digest}}'
```

The labels of the image name its distributions with their versions, as
`dev.pyjoyment.package.pyjo-aws`:

```sh
docker image inspect ghcr.io/pyjoyment/pyjoyment --format '{{json .Config.Labels}}'
```

The image has a signed attestation of its build in this repository, which `gh`
verifies:

```sh
gh attestation verify oci://ghcr.io/pyjoyment/pyjoyment:0.7.1-python3.15 -R pyjoyment/Pyjoyment-Docker-Images
```

## A script

The image runs `python -m app prefork` in `/app`, on the port of `PORT`, `3000`
by default: the script `app.py`, or the package `app` with its `__main__.py`,
which comes first when there are both:

```sh
docker run --rm -p 3000:3000 -v "$PWD:/app:ro" ghcr.io/pyjoyment/pyjoyment
```

`uv run` takes the dependencies of the inline metadata of the script, as
`# dependencies = ["Pyjoyment", "jinja2"]`, and downloads only those that the
image has not:

```sh
docker run --rm -p 3000:3000 -v "$PWD:/app:ro" ghcr.io/pyjoyment/pyjoyment uv run --script app.py daemon
```

## Kubernetes

The script is in a ConfigMap, and `uv run` starts it with its dependencies:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
spec:
  selector:
    matchLabels:
      app: myapp
  template:
    metadata:
      labels:
        app: myapp
    spec:
      containers:
        - name: myapp
          image: ghcr.io/pyjoyment/pyjoyment:0.7.1-python3.15
          command: [uv, run, --script, app.py, daemon]
          env:
            - name: PYJO_MODE
              value: development
          ports:
            - containerPort: 3000
          readinessProbe:
            tcpSocket:
              port: 3000
          volumeMounts:
            - name: app
              mountPath: /app
      volumes:
        - name: app
          configMap:
            name: myapp
```

```sh
kubectl create configmap myapp --from-file=app.py
kubectl apply -f myapp.yaml
```

On GKE, the nodes take an image of `docker.io` through `mirror.gcr.io` by
themselves.

uv asks PyPI for new versions of the dependencies of a script without a lock,
and the pod does not start when PyPI does not answer. Two ways need no PyPI:

- `UV_OFFLINE=1` in the environment takes the versions of the image, for a
  script whose dependencies are all in it,
- `uv lock --script app.py` writes `app.py.lock`, which goes into the ConfigMap
  too, with `--locked` in the command: uv downloads only the versions that the
  image has not.

## Google Cloud Run

Cloud Run runs the image itself, with the script of a secret of up to 64 KiB
mounted in `/app`, without a build and without a repository of Artifact
Registry:

```sh
gcloud secrets create myapp --data-file=app.py
gcloud run deploy myapp \
  --image docker.io/pyjoyment/pyjoyment:0.7.1-python3.15 \
  --set-secrets /app/app.py=myapp:1
```

The service account of the service needs the role Secret Manager Secret
Accessor on the secret. A new version of the script is a new version of the
secret:

```sh
gcloud secrets versions add myapp --data-file=app.py
gcloud run services update myapp --update-secrets /app/app.py=myapp:2
```

Cloud Run gives the file of a secret as a terminal, so `python app.py` and
`uv run --script app.py` would run it line by line, as the interactive
interpreter does, and end a function at its first empty line. The command of the
image, `python -m app prefork`, imports the script: keep `-m app` in a command of
your own.

An application of many files is in a bucket of Cloud Storage, mounted in the
same place:

```sh
gcloud run deploy myapp \
  --image docker.io/pyjoyment/pyjoyment:0.7.1-python3.15 \
  --add-volume name=app,type=cloud-storage,bucket=myapp-source,readonly=true \
  --add-volume-mount volume=app,mount-path=/app
```

The image has the packages of its list only. An application that needs others
is an image of its own, below, or an archive of `generate cloud-run-source` of
Pyjoyment.

## An image of its own

```dockerfile
FROM ghcr.io/pyjoyment/pyjoyment:0.7.1-python3.15
RUN uv pip install jinja2
COPY app.py ./
```

## License

[Artistic License 2.0](https://github.com/pyjoyment/Pyjoyment-Docker-Images/blob/main/LICENSE)

#!/usr/bin/env bash

# The images of the architectures, whose digests are the names of the files of a
# directory, as one image with the tags of tags.py in each registry:
# tag.sh 3.15 20261228 digests ghcr.io/pyjoyment/pyjoyment docker.io/pyjoyment/pyjoyment

set -euo pipefail

python=$1 date=$2 digests=$3
shift 3

if [[ ! ${date} =~ ^[0-9]{8}$ ]]; then
  echo "Not a date as 20261228: ${date}" >&2
  exit 1
fi

# The registries show the annotations of the index, not the labels of its images
labels=$(python labels.py "${python}")
mapfile -t annotations <<<"${labels}"

digest=
for image in "$@"; do
  mapfile -t tags < <(python tags.py "${python}" "${date}" "${image}")
  sources=("${digests}"/*)
  # An image of one architecture only would take the tags of both
  if [[ ${#sources[@]} -ne 2 ]]; then
    echo "Not the digests of two architectures: ${sources[*]}" >&2
    exit 1
  fi
  # The first tag has the date and never moves: a job that runs again finds the same images there
  if published=$(docker buildx imagetools inspect "${tags[0]}" --raw 2>/dev/null); then
    for source in "${sources[@]}"; do
      if [[ ${published} != *"sha256:${source##*/}"* ]]; then
        echo "${tags[0]} is published already: run the workflow with another date" >&2
        exit 1
      fi
    done
  fi
  docker buildx imagetools create "${tags[@]/#/--tag=}" "${annotations[@]/#/--annotation=index:}" \
    "${sources[@]/#"${digests}/"/"${image}@sha256:"}"

  # The same images give the same digest in every registry, which the attestations take
  pushed=$(docker buildx imagetools inspect "${tags[0]}" --format '{{.Manifest.Digest}}')
  if [[ -n ${digest} && ${pushed} != "${digest}" ]]; then
    echo "${image} has the digest ${pushed}, not ${digest}" >&2
    exit 1
  fi
  digest=${pushed}

  if [[ -n ${GITHUB_STEP_SUMMARY-} ]]; then
    # SC2016 "Expressions don't expand in single quotes": the backticks are those of Markdown
    # shellcheck disable=SC2016
    printf -- '- `%s`\n' "${tags[@]}" >>"${GITHUB_STEP_SUMMARY}"
  fi
done

echo "digest=${digest}" >>"${GITHUB_OUTPUT:-/dev/stdout}"

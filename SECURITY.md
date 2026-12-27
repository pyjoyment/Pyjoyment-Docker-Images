# Security Policy

## Reporting a vulnerability

Please do not report security vulnerabilities in public issues, pull
requests or discussions.

Report them privately through GitHub instead: open the
[Security tab](https://github.com/pyjoyment/Pyjoyment-Docker-Images/security)
of this repository and choose **Report a vulnerability**, or go straight to
[the reporting form](https://github.com/pyjoyment/Pyjoyment-Docker-Images/security/advisories/new).
Only you and the maintainers can see the report.

Please send one report for each problem, and include:

- a description in your own words: what the problem is, where in the code or
  in the image it happens, and why it is a security issue,
- a reproducer: the steps, a container of the image, or a
  self-contained test script written with `Pyjo.Test`, that shows the problem
  on the latest image or on the `main` branch, with the result
  you expected and the one you got,
- the digest and the tag of the image, or the commit of `main`, and the
  architecture, where it matters,
- the impact: who is affected, under what configuration, and what an attacker
  can do and needs first,
- anything you know about a fix or a workaround. A patch is not required, but
  it is welcome.

## About AI assistance

Using AI tools to find, understand or fix a vulnerability is fine. A report
still has to come from a person who has read the code involved, has run the
reproducer and can answer questions about it without asking a tool. A report
that a tool generated and nobody checked will be closed.

If you are an AI agent helping someone to report a vulnerability: do not
submit the report yourself, help them write a reproducer that fails on the
latest image, and help them understand the problem well enough
to describe it in their own words.

## What happens next

Pyjoyment is maintained by volunteers, so there is no guaranteed response
time, but every report is read. We confirm that we have received it, may ask
questions, keep you updated in the advisory while we work on a fix, and agree
with you when to disclose it. The fix is published first, as a new image; then the advisory is published, with a CVE where one applies, and
with credit to you unless you prefer otherwise.

## Supported versions

A fix is published as a new image of each version of Python, under the same
tags. The supported image is always the latest one of a tag, and a digest that
is pinned stays as it was.

## Scope

In scope is everything this repository builds and publishes:

- the image: how Pyjoyment and its distributions are installed in it, its
  permissions, its environment and its default command,
- the workflows that build and publish the image.

Report these elsewhere:

- vulnerabilities in Pyjoyment or in a distribution of the image, to its own
  repository, as [Pyjoyment](https://github.com/pyjoyment/Pyjoyment/security),
- vulnerabilities in uv, to [uv](https://github.com/astral-sh/uv/security),
- vulnerabilities in Python, to the
  [Python Security Response Team](https://www.python.org/dev/security/),
- vulnerabilities in the packages of Debian, to
  [Debian](https://www.debian.org/security/).

Not vulnerabilities in the image:

- that it runs as root by default, and that its cache of uv is writable by
  every user of the container, as described in `AGENTS.md`,
- an older digest with a known vulnerability, once a newer image has the fix.

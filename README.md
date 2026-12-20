# Salt-Manager

[![CI](https://github.com/rangertaha/salt-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/rangertaha/salt-manager/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org)
[![Django 5.2+](https://img.shields.io/badge/django-5.2%2B-green.svg)](https://www.djangoproject.com)
[![License](https://img.shields.io/github/license/rangertaha/salt-manager)](LICENSE)

A Django project for managing salt stack. The goal is to create a UI-based configuration management and monitoring platform that uses salt as the underlying framework.

Right now it keeps the inventory side of that: hosts and what runs on them, the SSH logins used to reach them, saved commands, uploaded packages, and a history of command runs. It doesn't run salt or any commands yet.

* Hosts with IP, MAC, OS, location, groups, services and SSH access
* SSH access entries with public keys only; there are no fields for passwords or private keys, and a private key pasted as the public key is rejected
* Saved commands and a read-only run history
* Package uploads (`.py`, `.sh`, `.sls`, `.zip`, `.tgz`, `.gz`, up to 10 MB), downloaded through the app, never served as plain files
* Every page needs a login, and each page checks the model's view, add, change or delete permission; the home page only shows what you can view. Forms and detail pages list the names of related hosts, services and access entries
* Users and their permissions are set in the admin

## Requirements

* Python 3.12 or newer
* [uv](https://docs.astral.sh/uv/)

## Installation

This is a new schema, so start with a fresh database rather than one from the old 2014 version.

    uv sync
    DJANGO_DEBUG=1 uv run python manage.py migrate
    DJANGO_DEBUG=1 uv run python manage.py createsuperuser

## Usage

    DJANGO_DEBUG=1 uv run python manage.py runserver

Then open http://127.0.0.1:8000/ and log in. The admin is at `/admin/`.

## Settings

These come from the environment:

* `DJANGO_SECRET_KEY`: required unless `DJANGO_DEBUG=1`
* `DJANGO_DEBUG`: `1` for local use
* `DJANGO_ALLOWED_HOSTS`: comma separated host names
* `DJANGO_CSRF_TRUSTED_ORIGINS`: comma separated origins such as `https://salt.example.com`, needed behind an HTTPS proxy
* `DJANGO_BEHIND_HTTPS_PROXY`: `1` to trust the proxy's `X-Forwarded-Proto` header
* `DJANGO_DB_PATH`: SQLite file, `db.sqlite3` by default
* `DJANGO_MEDIA_ROOT`: where uploaded packages go, `media/` by default. Don't serve it from the web server; packages are downloaded through the app

With debug off, session and CSRF cookies are only sent over HTTPS. Uploads are checked for size after they arrive, so cap the request body size in your web server too.

## Tests

    uv run pytest

## TODO

* Run commands on hosts through salt, and record them in the history
* Pull host details from salt grains
* Monitoring

## License

MIT, see [LICENSE](LICENSE).

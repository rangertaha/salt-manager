from datetime import timedelta
from typing import Any

import pytest
from django.contrib.auth.models import Permission, User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.models import Access, validate_public_key
from inventory.models import OS, Group, Host, Location, Service
from tasks.models import Command, Execution, Package

pytestmark = pytest.mark.django_db

KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBxexample user@host"


APPS = ["inventory", "access", "tasks"]


@pytest.fixture
def user() -> User:
    user = User.objects.create_user("alice", password="pw")
    user.user_permissions.set(Permission.objects.filter(content_type__app_label__in=APPS))
    return user


@pytest.fixture
def viewer(client: Client) -> Client:
    user = User.objects.create_user("bob", password="pw")
    user.user_permissions.set(Permission.objects.filter(codename__startswith="view_"))
    client.force_login(user)
    return client


@pytest.fixture
def logged_in(client: Client, user: User) -> Client:
    client.force_login(user)
    return client


@pytest.fixture
def host() -> Host:
    return Host.objects.create(name="Web 01", ip="10.0.0.5")


LIST_URLS = [
    "index",
    "host_list",
    "service_list",
    "location_list",
    "group_list",
    "os_list",
    "access_list",
    "command_list",
    "package_list",
    "execution_list",
]


@pytest.mark.parametrize("name", LIST_URLS)
def test_pages_need_login(client: Client, name: str) -> None:
    resp = client.get(reverse(name))
    assert resp.status_code == 302
    assert resp["Location"].startswith(reverse("login"))


def test_writes_need_login(client: Client, host: Host) -> None:
    resp = client.post(reverse("host_delete", args=[host.pk]))
    assert resp.status_code == 302
    assert Host.objects.filter(pk=host.pk).exists()
    resp = client.post(reverse("access_add"), {"name": "x", "username": "root", "port": 22})
    assert resp.status_code == 302
    assert not Access.objects.exists()


@pytest.mark.parametrize("name", LIST_URLS)
def test_pages_render(logged_in: Client, name: str) -> None:
    assert logged_in.get(reverse(name)).status_code == 200


def test_login_and_logout(client: Client, user: User) -> None:
    assert client.get(reverse("login")).status_code == 200
    resp = client.post(reverse("login"), {"username": "alice", "password": "pw"})
    assert resp.status_code == 302
    assert resp["Location"] == reverse("index")
    resp = client.post(reverse("logout"))
    assert resp.status_code == 302
    assert client.get(reverse("index")).status_code == 302


def test_host_crud(logged_in: Client) -> None:
    os_ = OS.objects.create(name="Ubuntu 24.04")
    group = Group.objects.create(name="web")
    loc = Location.objects.create(name="DC1", city="Austin")
    svc = Service.objects.create(name="nginx")
    acc = Access.objects.create(name="deploy", username="deploy", public_key=KEY)

    resp = logged_in.post(
        reverse("host_add"),
        {
            "name": "Web 02",
            "ip": "10.0.0.6",
            "mac": "00:1a:2b:3c:4d:5e",
            "os": os_.pk,
            "location": loc.pk,
            "groups": [group.pk],
            "services": [svc.pk],
            "access": [acc.pk],
            "active": "on",
        },
    )
    host = Host.objects.get(name="Web 02")
    assert resp.status_code == 302
    assert resp["Location"] == reverse("host_detail", args=[host.pk])
    assert list(host.groups.all()) == [group]

    page = logged_in.get(reverse("host_detail", args=[host.pk])).content.decode()
    assert "Ubuntu 24.04" in page
    assert "nginx" in page
    assert "deploy (deploy)" in page

    resp = logged_in.post(reverse("host_edit", args=[host.pk]), {"name": "Web 02", "ip": "10.0.0.7"})
    host.refresh_from_db()
    assert host.ip == "10.0.0.7"
    assert host.active is False

    assert logged_in.get(reverse("host_delete", args=[host.pk])).status_code == 200
    resp = logged_in.post(reverse("host_delete", args=[host.pk]), follow=True)
    assert not Host.objects.filter(pk=host.pk).exists()
    assert b"Deleted Web 02." in resp.content


@pytest.mark.parametrize(("field", "value"), [("ip", "999.1.1.1"), ("mac", "zz:zz"), ("name", "")])
def test_host_validation(logged_in: Client, field: str, value: str) -> None:
    data = {"name": "h", field: value}
    resp = logged_in.post(reverse("host_add"), data)
    assert resp.status_code == 200
    assert not Host.objects.exists()


def test_host_search(logged_in: Client) -> None:
    Host.objects.create(name="db-01", ip="10.0.1.1")
    Host.objects.create(name="web-01", ip="10.0.2.1")
    page = logged_in.get(reverse("host_list"), {"q": "10.0.2"}).content.decode()
    assert "web-01" in page
    assert "db-01" not in page


def test_list_escapes_html(logged_in: Client) -> None:
    Host.objects.create(name="<script>x</script>")
    page = logged_in.get(reverse("host_list")).content.decode()
    assert "<script>x</script>" not in page
    assert "&lt;script&gt;" in page


def test_list_pagination(logged_in: Client) -> None:
    for i in range(55):
        Service.objects.create(name=f"svc-{i:02d}")
    page = logged_in.get(reverse("service_list")).content.decode()
    assert "Page 1 of 2" in page


def test_unique_names(logged_in: Client) -> None:
    Service.objects.create(name="nginx")
    resp = logged_in.post(reverse("service_add"), {"name": "nginx"})
    assert resp.status_code == 200
    assert Service.objects.count() == 1


def test_str() -> None:
    assert str(Location.objects.create(name="DC1")) == "DC1"
    assert str(OS.objects.create(name="Debian")) == "Debian"
    assert str(Access(name="ops", username="root")) == "ops (root)"


@pytest.mark.parametrize("key", [KEY, "ecdsa-sha2-nistp256 AAAAE2VjZHNh", "ssh-rsa AAAAB3Nza comment here"])
def test_public_key_valid(key: str) -> None:
    validate_public_key(key)


@pytest.mark.parametrize(
    "key",
    [
        "-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n-----END OPENSSH PRIVATE KEY-----",
        "not a key",
        "ssh-ed25519",
        f"{KEY}\n{KEY}",
        "ssh-dss AAAAB3",
    ],
)
def test_public_key_rejected(key: str) -> None:
    with pytest.raises(ValidationError):
        validate_public_key(key)


def test_access_form_rejects_private_key(logged_in: Client) -> None:
    resp = logged_in.post(
        reverse("access_add"),
        {"name": "ops", "username": "root", "port": 22, "public_key": "-----BEGIN RSA PRIVATE KEY-----"},
    )
    assert resp.status_code == 200
    assert b"Only public keys are stored" in resp.content
    assert not Access.objects.exists()


def test_execution_status(user: User, host: Host) -> None:
    start = timezone.now()
    run = Execution(code="uptime", started=start)
    assert run.status == "running"
    run.ended = start + timedelta(seconds=3)
    assert run.status == "unknown"
    run.exit_code = 0
    assert run.status == "ok"
    run.exit_code = 2
    assert run.status == "error"
    cmd = Command.objects.create(name="uptime", code="uptime")
    saved = Execution.objects.create(command=cmd, host=host, user=user, code="uptime", stderr="")
    assert str(saved).startswith("uptime on Web 01 at ")
    assert str(Execution(code="x", started=start)).startswith("command on unknown host")


def test_history_is_read_only(logged_in: Client, host: Host) -> None:
    run = Execution.objects.create(code="uptime", host=host, stdout="up 3 days")
    page = logged_in.get(reverse("execution_detail", args=[run.pk])).content.decode()
    assert "up 3 days" in page
    assert reverse("execution_list") + "add/" not in page
    assert logged_in.get(reverse("execution_list") + "add/").status_code == 404
    index = logged_in.get(reverse("index")).content.decode()
    assert reverse("execution_detail", args=[run.pk]) in index


def test_package_upload_sets_user_and_downloads(logged_in: Client, user: User, client: Client) -> None:
    upload = SimpleUploadedFile("deploy.sh", b"#!/bin/sh\necho hi\n")
    resp = logged_in.post(reverse("package_add"), {"name": "deploy", "file": upload, "user": 999})
    assert resp.status_code == 302
    package = Package.objects.get()
    assert package.user == user
    assert str(package) == "deploy"

    resp = logged_in.get(reverse("package_download", args=[package.pk]))
    assert resp.status_code == 200
    assert resp["Content-Disposition"].startswith("attachment")
    assert b"".join(resp.streaming_content) == b"#!/bin/sh\necho hi\n"  # type: ignore[attr-defined]

    logged_in.post(reverse("logout"))
    resp = logged_in.get(reverse("package_download", args=[package.pk]))
    assert resp.status_code == 302


@pytest.mark.parametrize("name", ["evil.exe", "notes.txt"])
def test_package_rejects_extensions(logged_in: Client, name: str) -> None:
    resp = logged_in.post(reverse("package_add"), {"name": "x", "file": SimpleUploadedFile(name, b"x")})
    assert resp.status_code == 200
    assert not Package.objects.exists()


def test_package_size_limit(logged_in: Client, settings: Any) -> None:
    settings.PACKAGE_MAX_SIZE = 10
    resp = logged_in.post(reverse("package_add"), {"name": "x", "file": SimpleUploadedFile("a.sh", b"x" * 11)})
    assert resp.status_code == 200
    assert b"at most" in resp.content


def test_admin_pages(admin_client: Client, host: Host) -> None:
    for name in [
        "admin:inventory_host_changelist",
        "admin:inventory_service_changelist",
        "admin:access_access_changelist",
        "admin:tasks_command_changelist",
        "admin:tasks_execution_changelist",
        "admin:tasks_package_changelist",
    ]:
        assert admin_client.get(reverse(name)).status_code == 200


def test_admin_package_sets_user(admin_client: Client, admin_user: User) -> None:
    resp = admin_client.post(
        reverse("admin:tasks_package_add"),
        {"name": "p", "file": SimpleUploadedFile("a.sh", b"x"), "description": ""},
    )
    assert resp.status_code == 302
    assert Package.objects.get().user == admin_user


def test_migrations_are_current() -> None:
    from io import StringIO

    from django.core.management import call_command

    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


def test_settings_need_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib

    from django.core.exceptions import ImproperlyConfigured

    import saltmanager.settings as settings_module

    monkeypatch.delenv("DJANGO_SECRET_KEY", raising=False)
    monkeypatch.delenv("DJANGO_DEBUG", raising=False)
    with pytest.raises(ImproperlyConfigured):
        importlib.reload(settings_module)
    monkeypatch.setenv("DJANGO_DEBUG", "1")
    assert importlib.reload(settings_module).SECRET_KEY == "insecure-dev-only"
    monkeypatch.setenv("DJANGO_SECRET_KEY", "x")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "a.example")
    monkeypatch.delenv("DJANGO_DEBUG")
    reloaded = importlib.reload(settings_module)
    assert reloaded.DEBUG is False
    assert reloaded.ALLOWED_HOSTS == ["a.example"]


def test_names_that_slugify_the_same() -> None:
    # Older versions had unique slugs, and these pairs collided.
    Service.objects.create(name="Web 01")
    Service.objects.create(name="web-01")
    assert Service.objects.count() == 2


def test_viewer_can_read_but_not_write(viewer: Client, host: Host) -> None:
    assert viewer.get(reverse("host_list")).status_code == 200
    page = viewer.get(reverse("host_detail", args=[host.pk])).content.decode()
    assert reverse("host_edit", args=[host.pk]) not in page
    assert reverse("host_delete", args=[host.pk]) not in page
    assert reverse("host_add") not in viewer.get(reverse("host_list")).content.decode()
    assert viewer.get(reverse("host_add")).status_code == 403
    assert viewer.post(reverse("host_delete", args=[host.pk])).status_code == 403
    assert viewer.post(reverse("host_edit", args=[host.pk]), {"name": "x"}).status_code == 403
    assert Host.objects.get(pk=host.pk).name == "Web 01"


def test_no_permissions_gets_403(client: Client) -> None:
    client.force_login(User.objects.create_user("carol", password="pw"))
    assert client.get(reverse("host_list")).status_code == 403
    Execution.objects.create(code="uptime", stdout="secret-output")
    page = client.get(reverse("index")).content.decode()
    assert "Recent history" not in page
    assert reverse("host_list") not in page.split("navbar")[-1].split("<main")[-1]
    assert "don't have access" in page


def test_media_and_password_reset_not_routed(logged_in: Client) -> None:
    upload = SimpleUploadedFile("deploy.sh", b"echo hi")
    logged_in.post(reverse("package_add"), {"name": "deploy", "file": upload})
    path = Package.objects.get().file.name
    assert Client().get(f"/media/{path}").status_code == 404
    assert Client().get("/accounts/password_reset/").status_code == 404


def test_download_needs_view_permission(client: Client, logged_in: Client) -> None:
    logged_in.post(reverse("package_add"), {"name": "p", "file": SimpleUploadedFile("a.sh", b"x")})
    package = Package.objects.get()
    client.force_login(User.objects.create_user("dave", password="pw"))
    assert client.get(reverse("package_download", args=[package.pk])).status_code == 403


def test_download_missing_file_is_404(logged_in: Client) -> None:
    logged_in.post(reverse("package_add"), {"name": "p", "file": SimpleUploadedFile("a.sh", b"x")})
    package = Package.objects.get()
    package.file.storage.delete(package.file.name)
    assert logged_in.get(reverse("package_download", args=[package.pk])).status_code == 404


@pytest.mark.django_db(transaction=True)
def test_package_files_are_cleaned_up(logged_in: Client) -> None:
    logged_in.post(reverse("package_add"), {"name": "p", "file": SimpleUploadedFile("a.sh", b"x")})
    package = Package.objects.get()
    storage, first = package.file.storage, package.file.name
    logged_in.post(reverse("package_edit", args=[package.pk]), {"name": "p", "file": SimpleUploadedFile("b.sh", b"y")})
    package.refresh_from_db()
    assert not storage.exists(first)
    second = package.file.name
    assert storage.exists(second)
    logged_in.post(reverse("package_edit", args=[package.pk]), {"name": "renamed"})
    assert storage.exists(second)
    logged_in.post(reverse("package_delete", args=[package.pk]))
    assert not storage.exists(second)


def test_deleting_a_user_keeps_packages(logged_in: Client, user: User) -> None:
    logged_in.post(reverse("package_add"), {"name": "p", "file": SimpleUploadedFile("a.sh", b"x")})
    user.delete()
    assert Package.objects.get().user is None


@pytest.mark.parametrize("port", [0, 65536])
def test_access_port_range(logged_in: Client, port: int) -> None:
    resp = logged_in.post(reverse("access_add"), {"name": "ops", "username": "root", "port": port})
    assert resp.status_code == 200
    assert not Access.objects.exists()


def test_admin_history_is_read_only(admin_client: Client, host: Host) -> None:
    run = Execution.objects.create(code="uptime", host=host)
    assert admin_client.get(reverse("admin:tasks_execution_add")).status_code == 403
    resp = admin_client.post(reverse("admin:tasks_execution_change", args=[run.pk]), {"code": "rm -rf /"})
    run.refresh_from_db()
    assert run.code == "uptime"
    assert resp.status_code in (200, 403)


def test_weak_passwords_rejected() -> None:
    from django.contrib.auth.password_validation import validate_password

    with pytest.raises(ValidationError):
        validate_password("1")


def test_index_shows_only_permitted_counts(client: Client) -> None:
    user = User.objects.create_user("erin", password="pw")
    user.user_permissions.add(Permission.objects.get(codename="view_host"))
    client.force_login(user)
    main = client.get(reverse("index")).content.decode().split("<main")[-1]
    assert reverse("host_list") in main
    assert reverse("access_list") not in main
    assert "Recent history" not in main


@pytest.mark.django_db(transaction=True)
def test_shared_file_kept_until_unused(logged_in: Client, user: User) -> None:
    logged_in.post(reverse("package_add"), {"name": "a", "file": SimpleUploadedFile("a.sh", b"x")})
    first = Package.objects.get()
    second = Package.objects.create(name="b", file=first.file.name, user=user)
    storage, name = first.file.storage, first.file.name
    first.delete()
    assert storage.exists(name)
    second.delete()
    assert not storage.exists(name)


@pytest.mark.django_db(transaction=True)
def test_rolled_back_delete_keeps_file(logged_in: Client) -> None:
    from django.db import transaction

    logged_in.post(reverse("package_add"), {"name": "a", "file": SimpleUploadedFile("a.sh", b"x")})
    package = Package.objects.get()
    storage, name = package.file.storage, package.file.name
    with pytest.raises(RuntimeError), transaction.atomic():
        package.delete()
        raise RuntimeError
    assert storage.exists(name)
    assert Package.objects.filter(file=name).exists()


def test_admin_cannot_delete_history(admin_client: Client) -> None:
    run = Execution.objects.create(code="uptime")
    admin_client.post(reverse("admin:tasks_execution_delete", args=[run.pk]), {"post": "yes"})
    assert Execution.objects.filter(pk=run.pk).exists()


def test_settings_env_lists(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib

    import saltmanager.settings as settings_module

    monkeypatch.setenv("DJANGO_SECRET_KEY", "x")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "a.example, b.example ,")
    monkeypatch.setenv("DJANGO_CSRF_TRUSTED_ORIGINS", "https://a.example")
    monkeypatch.setenv("DJANGO_BEHIND_HTTPS_PROXY", "1")
    monkeypatch.setenv("DJANGO_DB_PATH", "")
    monkeypatch.setenv("DJANGO_MEDIA_ROOT", "")
    s = importlib.reload(settings_module)
    assert s.ALLOWED_HOSTS == ["a.example", "b.example"]
    assert s.CSRF_TRUSTED_ORIGINS == ["https://a.example"]
    assert s.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")
    assert s.SESSION_COOKIE_SECURE is True
    assert s.DATABASES["default"]["NAME"] == s.BASE_DIR / "db.sqlite3"
    assert s.MEDIA_ROOT == s.BASE_DIR / "media"

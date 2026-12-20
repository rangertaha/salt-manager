from django.urls import include, path

from core.views import crud_urls
from tasks.models import Command, Execution, Package
from tasks.views import PackageCreate, package_download

urlpatterns = [
    path(
        "commands/",
        include(
            crud_urls(
                Command,
                "command",
                fields=["name", "description", "code", "active"],
                columns=["name", "active"],
                search_fields=["name", "code"],
            )
        ),
    ),
    path(
        "packages/",
        include(
            crud_urls(
                Package,
                "package",
                fields=["name", "file", "description"],
                columns=["name", "file", "created"],
                detail_fields=["name", "file", "description", "user", "created"],
                search_fields=["name"],
                create_view=PackageCreate,
            )
        ),
    ),
    path("packages/<int:pk>/download/", package_download, name="package_download"),
    path(
        "history/",
        include(
            crud_urls(
                Execution,
                "execution",
                fields=[],
                columns=["started", "command", "host", "user", "exit_code"],
                detail_fields=["command", "host", "user", "code", "stdout", "stderr", "exit_code", "started", "ended"],
                editable=False,
            )
        ),
    ),
]

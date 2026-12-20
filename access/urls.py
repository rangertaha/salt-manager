from django.urls import include, path

from access.models import Access
from core.views import crud_urls

urlpatterns = [
    path(
        "",
        include(
            crud_urls(
                Access,
                "access",
                fields=["name", "username", "port", "public_key", "note", "active"],
                columns=["name", "username", "port", "active"],
                search_fields=["name", "username"],
            )
        ),
    ),
]

from django.urls import include, path

from core.views import crud_urls
from inventory.models import OS, Group, Host, Location, Service

urlpatterns = [
    path(
        "hosts/",
        include(
            crud_urls(
                Host,
                "host",
                fields=[
                    "name",
                    "description",
                    "ip",
                    "mac",
                    "os",
                    "cpu",
                    "memory",
                    "location",
                    "groups",
                    "services",
                    "access",
                    "active",
                ],
                columns=["name", "ip", "os", "location", "active"],
                search_fields=["name", "ip", "mac"],
            )
        ),
    ),
    path(
        "services/",
        include(
            crud_urls(
                Service,
                "service",
                fields=["name", "description", "active"],
                columns=["name", "active"],
                search_fields=["name"],
            )
        ),
    ),
    path(
        "locations/",
        include(
            crud_urls(
                Location,
                "location",
                fields=["name", "address", "city", "state", "phone", "description"],
                columns=["name", "city", "state"],
                search_fields=["name", "city"],
            )
        ),
    ),
    path("groups/", include(crud_urls(Group, "group", fields=["name", "description"], columns=["name"]))),
    path("os/", include(crud_urls(OS, "os", fields=["name", "description"], columns=["name"]))),
]

from django.contrib import admin

from inventory.models import OS, Group, Host, Location, Service


@admin.register(Host)
class HostAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["name", "ip", "os", "location", "active"]
    list_filter = ["active", "os", "location", "groups"]
    search_fields = ["name", "ip", "mac"]
    filter_horizontal = ["groups", "services", "access"]


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["name", "active"]
    search_fields = ["name"]


admin.site.register([Location, Group, OS])

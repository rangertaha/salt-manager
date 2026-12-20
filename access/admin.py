from django.contrib import admin

from access.models import Access


@admin.register(Access)
class AccessAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["name", "username", "port", "active"]
    search_fields = ["name", "username"]

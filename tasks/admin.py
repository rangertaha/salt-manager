from typing import Any

from django.contrib import admin
from django.http import HttpRequest

from tasks.models import Command, Execution, Package


@admin.register(Command)
class CommandAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["name", "active"]
    search_fields = ["name", "code"]


@admin.register(Execution)
class ExecutionAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["started", "command", "host", "user", "exit_code"]
    list_filter = ["command"]
    date_hierarchy = "started"

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False


@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["name", "user", "created"]
    readonly_fields = ["user"]

    def save_model(self, request: HttpRequest, obj: Any, form: Any, change: bool) -> None:
        if not change:
            obj.user = request.user
        super().save_model(request, obj, form, change)

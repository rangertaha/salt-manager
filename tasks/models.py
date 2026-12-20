from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.core.validators import FileExtensionValidator
from django.db import models, transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from core.models import Named, TimeStamped


class Command(Named):
    code = models.TextField(help_text="Shell or salt command to run on hosts.")
    active = models.BooleanField(default=True)


class Execution(models.Model):
    """A record of a command run on a host."""

    command = models.ForeignKey(Command, on_delete=models.SET_NULL, null=True, blank=True, related_name="executions")
    host = models.ForeignKey("inventory.Host", on_delete=models.SET_NULL, null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    code = models.TextField()
    stdout = models.TextField(blank=True)
    stderr = models.TextField(blank=True)
    exit_code = models.IntegerField(null=True, blank=True)
    started = models.DateTimeField(default=timezone.now)
    ended = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started", "-pk"]
        get_latest_by = "started"

    def __str__(self) -> str:
        return f"{self.command or 'command'} on {self.host or 'unknown host'} at {self.started:%Y-%m-%d %H:%M}"

    @property
    def status(self) -> str:
        if self.exit_code is None:
            return "running" if self.ended is None else "unknown"
        return "ok" if self.exit_code == 0 else "error"


def validate_package_size(value: UploadedFile[bytes]) -> None:
    if value.size is not None and value.size > settings.PACKAGE_MAX_SIZE:
        raise ValidationError(f"Packages can be at most {settings.PACKAGE_MAX_SIZE // (1024 * 1024)} MB.")


class Package(TimeStamped):
    """An uploaded package of scripts or states."""

    name = models.CharField(max_length=200)
    file = models.FileField(
        upload_to="packages/%Y/%m/%d",
        validators=[FileExtensionValidator(["py", "sh", "sls", "zip", "tgz", "gz"]), validate_package_size],
    )
    description = models.TextField(blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, editable=False)

    class Meta(TimeStamped.Meta):
        ordering = ["-created", "-pk"]

    def __str__(self) -> str:
        return self.name


def _delete_unused_file(storage: Any, name: str) -> None:
    """Delete ``name`` after the transaction commits, unless a package still uses it."""

    def delete() -> None:
        if not Package.objects.filter(file=name).exists():
            storage.delete(name)

    transaction.on_commit(delete)


@receiver(post_delete, sender=Package)
def delete_package_file(sender: type[Package], instance: Package, **kwargs: Any) -> None:
    if instance.file.name:
        _delete_unused_file(instance.file.storage, instance.file.name)


@receiver(pre_save, sender=Package)
def remember_old_package_file(sender: type[Package], instance: Package, **kwargs: Any) -> None:
    old = Package.objects.filter(pk=instance.pk).values_list("file", flat=True).first() if instance.pk else None
    instance._old_file = old  # type: ignore[attr-defined]


@receiver(post_save, sender=Package)
def delete_replaced_package_file(sender: type[Package], instance: Package, **kwargs: Any) -> None:
    old = getattr(instance, "_old_file", None)
    if old and old != instance.file.name:
        _delete_unused_file(instance.file.storage, old)

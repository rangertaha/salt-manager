from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from core.models import TimeStamped

KEY_TYPES = ("ssh-ed25519", "ssh-rsa", "ecdsa-sha2-nistp256", "ecdsa-sha2-nistp384", "ecdsa-sha2-nistp521")


def validate_public_key(value: str) -> None:
    text = value.strip()
    if "PRIVATE KEY" in text:
        raise ValidationError("That's a private key. Only public keys are stored.")
    parts = text.split()
    if len(parts) < 2 or parts[0] not in KEY_TYPES or "\n" in text:
        raise ValidationError("Enter one OpenSSH public key, such as 'ssh-ed25519 AAAA... user@host'.")


class Access(TimeStamped):
    """An SSH login for hosts. There are no fields for passwords or private keys."""

    name = models.CharField(max_length=200, unique=True)
    username = models.CharField(max_length=100)
    port = models.PositiveIntegerField(default=22, validators=[MinValueValidator(1), MaxValueValidator(65535)])
    public_key = models.TextField(blank=True, validators=[validate_public_key])
    note = models.TextField(blank=True)
    active = models.BooleanField(default=True)

    class Meta(TimeStamped.Meta):
        ordering = ["name"]
        verbose_name_plural = "access"

    def __str__(self) -> str:
        return f"{self.name} ({self.username})"

from django.core.validators import RegexValidator
from django.db import models

from core.models import Named, TimeStamped

mac_validator = RegexValidator(
    r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$", "Enter a MAC address like 00:1a:2b:3c:4d:5e."
)


class Location(Named):
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=50, blank=True)


class Group(Named):
    pass


class OS(Named):
    class Meta(Named.Meta):
        verbose_name = "OS"
        verbose_name_plural = "OSes"


class Service(Named):
    active = models.BooleanField(default=True)


class Host(TimeStamped):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    ip = models.GenericIPAddressField("IP", null=True, blank=True)
    mac = models.CharField("MAC", max_length=17, blank=True, validators=[mac_validator])
    os = models.ForeignKey(OS, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="OS")
    cpu = models.CharField("CPU", max_length=100, blank=True)
    memory = models.CharField(max_length=100, blank=True)
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True)
    groups = models.ManyToManyField(Group, blank=True, related_name="hosts")
    services = models.ManyToManyField(Service, blank=True, related_name="hosts")
    access = models.ManyToManyField("access.Access", blank=True, related_name="hosts")
    active = models.BooleanField(default=True)

    class Meta(TimeStamped.Meta):
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

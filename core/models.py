from django.db import models


class TimeStamped(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        get_latest_by = "created"


class Named(TimeStamped):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)

    class Meta(TimeStamped.Meta):
        abstract = True
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

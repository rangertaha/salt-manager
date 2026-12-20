from typing import Any

from django import template
from django.db import models

register = template.Library()


@register.filter
def field_value(obj: models.Model, name: str) -> Any:
    """The display value of field ``name`` on ``obj``: related names joined, booleans as yes/no."""
    field = obj._meta.get_field(name)
    if field.many_to_many:
        return ", ".join(str(o) for o in getattr(obj, name).all()) or "-"
    value = getattr(obj, name)
    if isinstance(value, bool):
        return "yes" if value else "no"
    if value is None or value == "":
        return "-"
    return value

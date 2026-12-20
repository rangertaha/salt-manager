"""Shared list, detail, create, update and delete views.

Each model gets the same pages from :func:`crud_urls`, so the templates in
``templates/crud`` serve every model.
"""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import models
from django.db.models import Q
from django.forms import CheckboxInput, ModelForm
from django.http import HttpRequest
from django.urls import URLPattern, path, reverse
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView


class CrudMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """Needs a login, then the model permission named by ``action``.

    Logged-in users without it get a 403.
    """

    model: Any
    request: HttpRequest
    action = "view"
    raise_exception = False
    url_prefix = ""
    columns: list[str] = []
    detail_fields: list[str] = []
    editable = True

    def get_permission_required(self) -> list[str]:
        meta = self.model._meta
        return [f"{meta.app_label}.{self.action}_{meta.model_name}"]

    def handle_no_permission(self) -> Any:
        # Send anonymous users to log in, and give logged-in users a 403.
        self.raise_exception = self.request.user.is_authenticated
        return super().handle_no_permission()

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context: dict[str, Any] = super().get_context_data(**kwargs)  # type: ignore[misc]
        meta = self.model._meta
        user = self.request.user
        context["can"] = {
            action: user.has_perm(f"{meta.app_label}.{action}_{meta.model_name}")
            for action in ("add", "change", "delete")
        }
        context.update(
            url_prefix=self.url_prefix,
            columns=[(meta.get_field(c).verbose_name, c) for c in self.columns],
            detail_fields=[(meta.get_field(f).verbose_name, f) for f in self.detail_fields],
            verbose_name=meta.verbose_name,
            verbose_name_plural=meta.verbose_name_plural,
            editable=self.editable,
        )
        return context


class CrudList(CrudMixin, ListView):  # type: ignore[type-arg]
    template_name = "crud/list.html"
    paginate_by = 50
    search_fields: list[str] = []

    def get_queryset(self) -> Any:
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        if q and self.search_fields:
            cond = Q()
            for field in self.search_fields:
                cond |= Q(**{f"{field}__icontains": q})
            qs = qs.filter(cond)
        return qs

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["q"] = self.request.GET.get("q", "")
        context["searchable"] = bool(self.search_fields)
        return context


class CrudDetail(CrudMixin, DetailView):  # type: ignore[type-arg]
    template_name = "crud/detail.html"


class CrudSaveMixin(CrudMixin):
    template_name: str | None = "crud/form.html"

    def get_form(self, form_class: Any = None) -> Any:
        form = super().get_form(form_class)  # type: ignore[misc]
        for field in form.fields.values():
            css = "form-check-input" if isinstance(field.widget, CheckboxInput) else "form-control"
            field.widget.attrs.setdefault("class", css)
        return form

    def get_success_url(self) -> str:
        return reverse(f"{self.url_prefix}_detail", args=[self.object.pk])  # type: ignore[attr-defined]

    def form_valid(self, form: ModelForm) -> Any:  # type: ignore[type-arg]
        response = super().form_valid(form)  # type: ignore[misc]
        messages.success(self.request, f"Saved {self.object}.")  # type: ignore[attr-defined]
        return response


class CrudCreate(CrudSaveMixin, CreateView):  # type: ignore[type-arg]
    action = "add"


class CrudUpdate(CrudSaveMixin, UpdateView):  # type: ignore[type-arg]
    action = "change"


class CrudDelete(CrudMixin, DeleteView):  # type: ignore[type-arg]
    action = "delete"
    template_name = "crud/confirm_delete.html"

    def get_success_url(self) -> str:
        return reverse(f"{self.url_prefix}_list")

    def form_valid(self, form: Any) -> Any:
        name = str(self.object)
        response = super().form_valid(form)
        messages.success(self.request, f"Deleted {name}.")
        return response


def crud_urls(
    model: type[models.Model],
    prefix: str,
    fields: list[str],
    columns: list[str],
    search_fields: list[str] | None = None,
    detail_fields: list[str] | None = None,
    create_view: type[CrudCreate] = CrudCreate,
    editable: bool = True,
) -> list[URLPattern]:
    """URL patterns for the list, detail, add, edit and delete pages of ``model``."""
    common: dict[str, Any] = {
        "model": model,
        "url_prefix": prefix,
        "columns": columns,
        "detail_fields": detail_fields or fields,
        "editable": editable,
    }
    urls = [
        path("", CrudList.as_view(search_fields=search_fields or [], **common), name=f"{prefix}_list"),
        path("<int:pk>/", CrudDetail.as_view(**common), name=f"{prefix}_detail"),
    ]
    if editable:
        urls += [
            path("add/", create_view.as_view(fields=fields, **common), name=f"{prefix}_add"),
            path("<int:pk>/edit/", CrudUpdate.as_view(fields=fields, **common), name=f"{prefix}_edit"),
            path("<int:pk>/delete/", CrudDelete.as_view(**common), name=f"{prefix}_delete"),
        ]
    return urls


class IndexView(LoginRequiredMixin, TemplateView):
    template_name = "index.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        from access.models import Access
        from inventory.models import Host, Service
        from tasks.models import Command, Execution, Package

        context = super().get_context_data(**kwargs)
        user = self.request.user
        models_shown: list[tuple[str, Any, str]] = [
            ("Hosts", Host, "host_list"),
            ("Services", Service, "service_list"),
            ("Access", Access, "access_list"),
            ("Commands", Command, "command_list"),
            ("Packages", Package, "package_list"),
            ("History", Execution, "execution_list"),
        ]
        context["counts"] = [
            (label, model.objects.count(), url)
            for label, model, url in models_shown
            if user.has_perm(f"{model._meta.app_label}.view_{model._meta.model_name}")
        ]
        context["show_recent"] = user.has_perm("tasks.view_execution")
        if context["show_recent"]:
            context["recent"] = Execution.objects.select_related("command", "host", "user")[:10]
        return context

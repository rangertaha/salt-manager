from typing import Any

from django.contrib.auth.decorators import login_required, permission_required
from django.forms import ModelForm
from django.http import FileResponse, Http404, HttpRequest
from django.shortcuts import get_object_or_404

from core.views import CrudCreate
from tasks.models import Package


class PackageCreate(CrudCreate):
    def form_valid(self, form: ModelForm) -> Any:  # type: ignore[type-arg]
        form.instance.user = self.request.user
        return super().form_valid(form)


@login_required
@permission_required("tasks.view_package", raise_exception=True)
def package_download(request: HttpRequest, pk: int) -> FileResponse:
    package = get_object_or_404(Package, pk=pk)
    try:
        handle = package.file.open("rb")
    except FileNotFoundError:
        raise Http404("package file is missing") from None
    return FileResponse(handle, as_attachment=True, filename=package.file.name.rsplit("/", 1)[-1])

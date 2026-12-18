"""Compatibility route for the former standalone course pathway."""
from django.http import Http404
from django.urls import reverse
from django.views.decorators.http import require_safe

from learning.public_learning import enabled
from learning.route_consolidation import legacy_redirect
from .learning_library import is_learning_host


@require_safe
def overview(request):
    if not is_learning_host(request) or not enabled():
        raise Http404
    return legacy_redirect(request, reverse("public_learning:guest_home"))

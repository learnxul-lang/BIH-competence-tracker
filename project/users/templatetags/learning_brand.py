"""Brand only public authentication pages on the Learning host."""
from django import template

register = template.Library()
ACCOUNT_ROUTES = frozenset({"login", "register", "password_reset", "password_reset_done",
                            "password_reset_confirm", "password_reset_complete"})

@register.simple_tag
def learning_account(request):
    from users.learning_library import is_learning_host
    match = getattr(request, "resolver_match", None)
    return bool(request and match and match.namespace == "users"
                and match.url_name in ACCOUNT_ROUTES and is_learning_host(request))

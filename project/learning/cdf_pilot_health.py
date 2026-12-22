"""Read-only readiness diagnostic; never disclose DSNs, accounts or data."""
from django.db import connection, DatabaseError
from django.db.migrations.recorder import MigrationRecorder
from django.http import JsonResponse, Http404
from django.core.exceptions import PermissionDenied
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from users.access import unrestricted_learning
from users.learning_library import is_learning_host
from .public_learning import flag
from .cdf_pilot import cohort_required, cohort_ids
from .models import CDFGatewayTheoryAttempt, CDFGatewayTheoryGrade, CDFGatewaySectionAttempt, CDFGatewaySectionGrade

TARGETS = {"0012_cdf_gateway_theory", "0013_cdf_gateway_sections"}
MODELS = (CDFGatewayTheoryAttempt, CDFGatewayTheoryGrade, CDFGatewaySectionAttempt, CDFGatewaySectionGrade)

def database_readiness():
    try:
        applied = MigrationRecorder(connection).applied_migrations()
        migrations = {name: ("learning",name) in applied for name in sorted(TARGETS)}
        with connection.cursor() as cursor:
            tables = set(connection.introspection.table_names(cursor))
            schema_ok = True
            for model in MODELS:
                if model._meta.db_table not in tables:
                    schema_ok = False
                    continue
                columns = {item.name for item in connection.introspection.get_table_description(cursor,model._meta.db_table)}
                schema_ok = schema_ok and {field.column for field in model._meta.local_fields} <= columns
        return {"database_accessible": True,"migrations":migrations,"schema_columns_present":bool(schema_ok),
                "ready":bool(all(migrations.values()) and schema_ok)}
    except DatabaseError:
        return {"database_accessible":False,"migrations":{},"schema_columns_present":False,"ready":False}

@never_cache
@require_safe
def readiness(request):
    if not is_learning_host(request):
        raise Http404
    if not unrestricted_learning(request.user):
        raise PermissionDenied
    status=database_readiness()
    return JsonResponse({**status,
        "pilot_enabled":flag("BIH_CDF_GATEWAY_PILOT_ENABLED"),
        "credit_enabled":flag("BIH_CDF_GATEWAY_CREDIT_ENABLED"),
        "cohort_required":cohort_required(),"cohort_size":len(cohort_ids())},
        status=200 if status["ready"] else 503, headers={"X-Robots-Tag":"noindex, nofollow, noarchive"})

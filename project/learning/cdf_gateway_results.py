"""Read-only aggregation of independently recorded results."""
from .cdf_gateway import VERSION, eligibility, qualification
from .models import CDFGatewayTheoryGrade, CDFGatewaySectionGrade

def official_marks(user):
    marks={}
    a=CDFGatewayTheoryGrade.objects.filter(attempt__user=user,attempt__version=VERSION,attempt__status__in=["submitted","expired"]).values_list("total",flat=True).first()
    if a is not None:
        marks["A"]=a
    for section,total in CDFGatewaySectionGrade.objects.filter(attempt__user=user,attempt__version=VERSION,
            attempt__status__in=["submitted","expired"]).values_list("attempt__section","total"):
        marks[section]=total
    return marks

def official_qualification(user,checks=None):
    checks=eligibility(user) if checks is None else checks
    return qualification(official_marks(user),checks["eligible"])

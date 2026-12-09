"""Bounded exercise configuration; test execution is always advisory in the browser."""
import json
import math
import re

from django import forms
from django.core.exceptions import ValidationError


def validate_cases(raw):
    try:
        cases = json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
    except (ValueError, TypeError, RecursionError):
        raise ValidationError("Enter a valid JSON list of function tests.")
    if not isinstance(cases, list) or len(cases) > 20:
        raise ValidationError("Use at most 20 tests.")
    def bounded(value, depth=0):
        if depth > 8:
            return False
        if value is None or type(value) is bool:
            return True
        if type(value) is int:
            return abs(value) <= 10**15
        if type(value) is float:
            return math.isfinite(value)
        if type(value) is str:
            return len(value) <= 1000
        if type(value) is list:
            return len(value) <= 100 and all(bounded(x, depth+1) for x in value)
        if type(value) is dict:
            return len(value) <= 100 and all(type(k) is str and len(k) <= 100 and bounded(v, depth+1) for k,v in value.items())
        return False
    for case in cases:
        if not isinstance(case, dict) or set(case) != {"name", "function", "args", "expected"}:
            raise ValidationError("Each test needs name, function, args and expected.")
        if (not isinstance(case["name"], str) or not 1 <= len(case["name"]) <= 120
                or not isinstance(case["function"], str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}", case["function"])
                or not isinstance(case["args"], list) or not bounded(case["args"]) or not bounded(case["expected"])):
            raise ValidationError("Invalid test name, function or bounded JSON argument/result.")
    if len(json.dumps(cases, ensure_ascii=True)) > 4800:
        raise ValidationError("Test suite is too large (maximum 4,800 JSON characters).")
    return cases


class ExerciseForm(forms.Form):
    starter = forms.CharField(required=False, max_length=16000, widget=forms.Textarea(attrs={"rows": 8}), strip=False)
    public_tests = forms.CharField(required=False, max_length=4800, widget=forms.Textarea(attrs={"rows": 8}), help_text='JSON list: [{"name":"Example","function":"add","args":[2,3],"expected":5}]')
    assessor_tests = forms.CharField(required=False, max_length=4800, widget=forms.Textarea(attrs={"rows": 8}), help_text="Same format. Only authorized grading staff receive these cases. Not a hardened hidden-test runner.")
    rubric = forms.CharField(max_length=4000, widget=forms.Textarea(attrs={"rows": 5}), initial="Practical implementation: 60; technical defence: 30; live modification and documentation: 10.")

    def clean_public_tests(self):
        return validate_cases(self.cleaned_data["public_tests"] or "[]")

    def clean_assessor_tests(self):
        return validate_cases(self.cleaned_data["assessor_tests"] or "[]")


class GradeForm(forms.Form):
    practical = forms.IntegerField(min_value=0, max_value=60)
    defence = forms.IntegerField(min_value=0, max_value=30)
    documentation = forms.IntegerField(min_value=0, max_value=10)
    feedback = forms.CharField(max_length=4000, widget=forms.Textarea(attrs={"rows": 6}))
    test_evidence = forms.CharField(required=False, max_length=4000, widget=forms.Textarea(attrs={"rows": 4}), help_text="Record observed test results and verification method; browser reports alone are advisory.")
    confirm = forms.BooleanField(label="I independently assessed this submitted work and verified the marks; I am not relying solely on a participant's browser results.")

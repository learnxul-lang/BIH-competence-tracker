"""Immutable V3 pilot curriculum and progression. V2 remains the production gateway."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from django.db.models import F
from users.access import unrestricted_learning
from .models import FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission
from .python_assessment import validate_cases

VERSION = "v3-2026-12-11"
REVISION = hashlib.sha1(VERSION.encode(),usedforsecurity=False).hexdigest()
LESSON_KEY = hashlib.sha256(("BIH-common-data-"+VERSION).encode()).hexdigest()
THRESHOLD = 80
PASS_MARK = 65

@lru_cache(maxsize=1)
def curriculum():
    data = json.loads(Path(__file__).with_name("foundation_v3.json").read_text(encoding="utf-8"))
    assert data["version"] == VERSION
    return data

def units():
    data = curriculum()
    result=[]
    for phase, name in enumerate(data["phases"],1):
        for lab in data["labs"]:
            if lab["phase"] == phase:
                result.append({**lab,"kind":"lab","key":"lab-"+lab["id"]})
        result.append({**data["phase_assessments"][phase-1],"kind":"phase","phase":phase,"key":"phase-"+str(phase)})
    result.append({**data["capstone"],"kind":"capstone","phase":7,"key":"capstone"})
    return result

def activity_key(unit, attempt):
    return hashlib.sha256(f"{VERSION}:{unit}:{attempt}".encode()).hexdigest()

def mark_for(record):
    grade=record.grades.first() if record and record.status=="submitted" else None
    return grade.total if grade else None

def snapshot(user):
    bypass = unrestricted_learning(user)
    progress={r.unit:r for r in FoundationUnitProgress.objects.filter(user=user,version=VERSION)}
    # Preserve a passed attempt; later voluntary practice does not revoke it.
    mastered_units=FoundationPracticeAttempt.objects.filter(user=user,version=VERSION,total__gt=0).annotate(
        scaled_correct=F("correct")*100).filter(scaled_correct__gte=F("total")*THRESHOLD).order_by().values_list("unit",flat=True).distinct()
    mastery=dict.fromkeys(mastered_units,True)
    submissions={r.activity_key:r for r in LessonSubmission.objects.filter(user=user,lesson_key=LESSON_KEY,revision=REVISION).prefetch_related("grades")}
    result=[]
    open_next=True
    for unit in units():
        key=unit["key"]
        attempts=[]
        index=1
        while activity_key(key,index) in submissions:
            attempts.append(submissions[activity_key(key,index)])
            index+=1
        record=attempts[-1] if attempts else None
        mark=mark_for(record)
        passed=(any(r.status=="submitted" for r in attempts) if unit["kind"]=="lab" else
                bool(record and record.status=="submitted" and mark is not None and mark>=PASS_MARK))
        result.append({**unit,"unlocked":bypass or open_next,"progress":progress.get(key),"mastered":mastery.get(key,False),
            "record":record,"attempts":attempts,"attempt_no":index-1 if attempts else 1,"mark":mark,"complete":passed,
            "lab_open":bypass or (open_next and (unit["kind"]!="lab" or mastery.get(key,False)))})
        open_next=open_next and passed
    return result

def json_equal(actual, expected):
    if isinstance(expected,bool) or isinstance(actual,bool):
        return type(actual) is type(expected) and actual==expected
    if isinstance(expected,(int,float)) and isinstance(actual,(int,float)):
        return actual==expected
    if type(actual) is not type(expected):
        return False
    if isinstance(expected,list):
        return len(actual)==len(expected) and all(json_equal(a,b) for a,b in zip(actual,expected))
    if isinstance(expected,dict):
        return actual.keys()==expected.keys() and all(json_equal(actual[k],v) for k,v in expected.items())
    return actual==expected

def check_question(question, value):
    if question["kind"] in {"choice","code"}:
        return value.strip()==question["answer"]
    try:
        parsed=json.loads(value,parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
        return json_equal(parsed,question["answer"])
    except (ValueError,TypeError,RecursionError):
        return False

def practice_feedback(unit, answers):
    return [{"id":q["id"],"prompt":q["prompt"],"correct":check_question(q,answers.get(q["id"],"")),
             "expected":q["answer"] if q["kind"]!="output" else json.dumps(q["answer"],ensure_ascii=False),
             "hint":q["hint"]} for q in unit["questions"]]

def exercise_defaults(unit):
    if unit["kind"]!="lab":
        return {"language":"manual","starter":"","public_tests":[],"assessor_tests":[],"rubric":"Practical /60, technical defence /30, documentation and modification /10. Independently assess all required evidence."}
    return {"language":"python","starter":unit["starter"],"public_tests":validate_cases(json.dumps(unit["tests"])),
            "assessor_tests":[],"rubric":"Practical /60, technical defence /30, documentation and modification /10. "+unit["task"]+" Browser tests are advisory."}

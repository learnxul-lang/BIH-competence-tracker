"""Versioned optional learning supplements, isolated from foundation assessment."""
import ast
import hashlib
import json
import random
import secrets
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from django.utils import timezone
from django.core import signing
from django.utils.dateparse import parse_datetime
from .foundation_teaching import for_unit

# Change the schema revision when question construction or marking changes.
SCHEMA = "mastery-2"
SOURCE = Path(__file__).with_name("mastery_content.json")
VERSION = hashlib.sha1(SCHEMA.encode() + SOURCE.read_bytes() + SOURCE.with_name("foundation_teaching.json").read_bytes() + SOURCE.with_name("foundation_guided.json").read_bytes() + SOURCE.with_name("foundation_videos.json").read_bytes(), usedforsecurity=False).hexdigest()
INTERVALS = (1, 3, 7, 14, 30)


@lru_cache(maxsize=1)
def content():
    return json.loads(SOURCE.read_text(encoding="utf-8"))


def supplement(unit):
    return content().get(unit.get("id")) if unit["kind"] == "lab" else None


def bank(unit):
    """Stable supplementary question IDs, never used for the mastery gate."""
    note = supplement(unit)
    if not note:
        return []
    result = []
    def add(key, level, kind, prompt, answer, explanation, **extra):
        result.append(dict(id=key, level=level, kind=kind, prompt=prompt,
                           answer=answer, explanation=explanation,
                           concept=extra.pop("concept", "application"), **extra))
    readiness = note["readiness"]
    add("readiness", "beginner", "choice", readiness["prompt"], readiness["answer"],
        "Prerequisite check: "+note["prerequisite"], choices=[readiness["answer"],readiness["distractor"]],
        hint=note["prerequisite"], concept="prerequisites")
    glossary = note["glossary"]
    for i, term in enumerate(glossary):
        add("term-" + str(i+1), "beginner", "choice",
            "Which definition best describes " + term["term"] + "?",
            term["definition"], term["definition"],
            choices=[item["definition"] for item in glossary], hint="Recall the glossary.", concept=term["term"])
    for i, example in enumerate(note["examples"]):
        add("predict-" + str(i+1), "intermediate", "text",
            "Predict the printed output. Equivalent Python literal formatting is accepted.",
            example["output"], note["explanation"], code=example["code"],
            hint="Trace each operation using the topic explanation.", concept="execution and results")
    debug = note["debug"]
    add("debug", "advanced", "repair", "Repair the snippet: "+debug["goal"]+" Match the taught approach; other valid algorithms can be explored in Python Studio.",
        debug["fix"], debug["reason"], code=debug["code"],
        hint="Compare the requirement with the operation and its edge cases.", concept="debugging and edge cases")
    # Reconstruct the *shown* program, not the only possible valid solution.
    example = next((e for e in note["examples"] if len(e["code"].splitlines()) >= 3), None)
    if example:
        lines = example["code"].splitlines()
        sequence = ",".join(str(i+1) for i in range(len(lines)))
        add("order", "advanced", "order",
            "Reconstruct the demonstrated program. Enter line numbers in execution-source order, separated by commas.",
            sequence, "Compare the reconstructed program with the worked example.",
            lines=list(enumerate(lines,1)), code_after=example["code"],
            hint="Imports and definitions precede the operations using them; preserve indentation.", concept="execution and results")
    # Syntax retrieval is distinct from the official questions and explicitly linked to teaching.
    syntax = for_unit(unit)["syntax"]
    for i, row in enumerate(syntax):
        choices = list(dict.fromkeys(item["meaning"] for item in syntax))
        if len(choices) >= 2:
            add("syntax-" + str(i+1), "beginner", "choice", "What does this code do?",
                row["meaning"], row["meaning"], code=row["code"], choices=choices,
                hint="Check the syntax section of the lesson.", concept="syntax and operations")
    return result


def option_id(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def decode_choice(question, value):
    return next((choice for choice in question.get("choices",[]) if option_id(choice)==value), None)


def public_question(question, *, user_id=None, unit=None):
    public = {k:v for k,v in question.items() if k not in {"answer", "explanation", "code_after", "choices", "labels"}}
    if question["kind"] == "choice":
        labels = question.get("labels", {})
        choices = list(question["choices"])
        random.SystemRandom().shuffle(choices)
        public["options"] = [{"value": option_id(value), "label": labels.get(value,value)} for value in choices]
    if question["kind"] == "order":
        payload={"user":str(user_id),"unit":unit,"version":VERSION,
                 "question":question["id"],"nonce":secrets.token_hex(16)}
        ids=order_layout(question,payload)
        public["lines"] = list(enumerate([question["lines"][i-1][1] for i in ids],1))
        public["layout"] = signing.dumps(payload, salt="mastery-order")
    return public


def order_layout(question,payload):
    # Secret-key derived permutation: signed token does not expose source positions.
    seed=signing.Signer(salt="mastery-layout").signature(json.dumps(payload,sort_keys=True))
    ids=list(range(1,len(question["lines"])+1))
    random.Random(seed).shuffle(ids)
    if ids==sorted(ids) or ids==sorted(ids,reverse=True):
        ids[0],ids[1]=ids[1],ids[0]
    return ids


def decode_order(question, answer, token, user_id, unit):
    try:
        payload = signing.loads(token, salt="mastery-order", max_age=86400)
        if len(answer)>1500 or len(token)>2000:
            return None
        ids = order_layout(question,payload)
        numbers = [int(part.strip()) for part in answer.split(",")]
        if (payload["user"] != str(user_id) or payload["unit"] != unit or
            payload["version"] != VERSION or payload["question"] != question["id"] or
            sorted(ids) != list(range(1,len(question["lines"])+1)) or
            sorted(numbers) != list(range(1,len(ids)+1))):
            return None
        return ",".join(str(ids[i-1]) for i in numbers)
    except (signing.BadSignature, ValueError, KeyError, TypeError, IndexError):
        return None


def safe_literal(value):
    # Bounded, literal-only parsing; never eval, import or execute learner code.
    if len(value)>1500:
        raise ValueError("Too long")
    tree = ast.parse(value.strip(), mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 300:
        raise ValueError("Too complex")
    return ast.literal_eval(tree)


def equivalent(a,b):
    if isinstance(a,bool) or isinstance(b,bool):
        return type(a) is type(b) and a==b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        return a==b
    if type(a) is not type(b):
        return False
    if isinstance(a,(tuple,list)):
        return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    if isinstance(a,dict):
        # Match keys with type-aware equivalence rather than Python's bool/int equality.
        return len(a)==len(b) and all(any(equivalent(k,j) and equivalent(v,w)
            for j,w in b.items()) for k,v in a.items())
    if isinstance(a,set):
        return len(a)==len(b) and all(any(equivalent(x,y) for y in b) for x in a)
    return a==b


def check(question, answer):
    if question["kind"] == "order":
        answer = ",".join(part.strip() for part in answer.split(","))
    expected = question["answer"]
    if question["kind"] == "repair" and len(answer)>1500:
        return False
    if answer.strip() == expected.strip():
        return True
    if question["kind"] == "text":
        try:
            return equivalent(safe_literal(answer),safe_literal(expected))
        except (ValueError,SyntaxError,TypeError,RecursionError,OverflowError):
            return False
    if question["kind"] == "repair":
        try:
            # Structural comparison accepts formatting/comments/quote changes,
            # not arbitrary equivalent programs. Nothing is executed here.
            from textwrap import dedent
            return ast.dump(ast.parse(dedent(answer).strip())) == ast.dump(ast.parse(dedent(expected).strip()))
        except (ValueError,SyntaxError,TypeError,RecursionError):
            return False
    return False


def due(record, now=None):
    now = now or timezone.now()
    if not record or not record.responses:
        return True
    return any(item.get("due", "") <= now.isoformat() for item in record.responses.values())


def select_question(questions, record, level="all", requested=""):
    candidates = [q for q in questions if level == "all" or q["level"] == level]
    if not candidates:
        candidates = questions
    if requested:
        match = next((q for q in candidates if q["id"] == requested), None)
        if match:
            return match
    responses = record.responses if record else {}
    now = timezone.now().isoformat()
    # Due questions first, then new questions, then least recently reviewed.
    return min(candidates, key=lambda q: (
        1 if q["id"] not in responses else 0 if responses[q["id"]].get("due","") <= now else 2,
        responses.get(q["id"],{}).get("due",""), q["id"]))


def apply_response(record, question, answer, now=None):
    now = now or timezone.now()
    correct = check(question, answer)
    old = record.responses.get(question["id"], {})
    previous_due = parse_datetime(old.get("due","")) if old.get("due") else None
    eligible = previous_due is None or previous_due <= now
    streak = int(old.get("streak",0))
    if not correct:
        streak = 0
        # Repeated wrong answers do not push a previously scheduled retry indefinitely.
        next_due = min(previous_due,now+timedelta(minutes=10)) if previous_due and not eligible else now+timedelta(minutes=10)
    elif eligible:
        streak = min(streak+1,len(INTERVALS))
        next_due = now+timedelta(days=INTERVALS[streak-1])
    else:
        next_due = previous_due
    delayed = bool(previous_due and eligible and correct)
    display_answer=answer
    if question["kind"]=="order":
        try:
            display_answer="\n".join(question["lines"][int(i)-1][1] for i in answer.split(","))
        except (ValueError,IndexError):
            display_answer=answer
    record.responses[question["id"]] = {
        "correct": correct, "streak": streak, "attempts": int(old.get("attempts",0))+1,
        "due": next_due.isoformat(), "answer": answer, "reviewed": now.isoformat(),
        "delayed":delayed,"eligible":eligible,"display_answer":display_answer,
    }
    record.last_question = ""
    return correct


def schema_ready():
    """Keep the established course usable during an additive migration rollout."""
    from django.db import connection
    from .models import MasteryStudyRecord, MasteryContentReview, MasteryStudyAttempt
    with connection.cursor() as cursor:
        present=set(connection.introspection.table_names(cursor))
    return {model._meta.db_table for model in (MasteryStudyRecord,MasteryContentReview,MasteryStudyAttempt)}.issubset(present)

"""Versioned optional learning supplements, isolated from foundation assessment."""
import hashlib
import json
import random
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from django.utils import timezone
from .foundation_teaching import for_unit

# Change the schema revision when question construction or marking changes.
SCHEMA = "mastery-1"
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
                           answer=answer, explanation=explanation, **extra))
    readiness = note["readiness"]
    add("readiness", "beginner", "choice", readiness["prompt"], readiness["answer"],
        "Prerequisite check: "+note["prerequisite"], choices=[readiness["answer"],readiness["distractor"]],
        hint=note["prerequisite"])
    glossary = note["glossary"]
    for i, term in enumerate(glossary):
        add("term-" + str(i+1), "beginner", "choice",
            "Which definition best describes " + term["term"] + "?",
            term["definition"], term["definition"],
            choices=[item["definition"] for item in glossary], hint="Recall the glossary.")
    for i, example in enumerate(note["examples"]):
        add("predict-" + str(i+1), "intermediate", "text",
            "Predict the exact printed output (Python representation, not JSON).",
            example["output"], note["explanation"], code=example["code"],
            hint="Trace each operation using the topic explanation.")
    debug = note["debug"]
    add("debug", "advanced", "choice", "Which version fixes the mistake?",
        debug["fix"], debug["reason"], code=debug["code"],
        choices=[debug["code"], debug["fix"]],
        hint="Compare the requirement with the operation and its edge cases.")
    # Reconstruct the *shown* program, not the only possible valid solution.
    example = next((e for e in note["examples"] if len(e["code"].splitlines()) >= 3), None)
    if example:
        lines = example["code"].splitlines()
        labels = list(reversed(lines))
        sequence = ",".join(str(len(lines)-i) for i in range(len(lines)))
        add("order", "advanced", "order",
            "Reconstruct the demonstrated program. Enter line numbers in execution-source order, separated by commas.",
            sequence, "Compare the reconstructed program with the worked example.",
            lines=list(enumerate(labels,1)), code_after=example["code"],
            hint="Imports and definitions precede the operations using them; preserve indentation.")
    # Syntax retrieval is distinct from the official questions and explicitly linked to teaching.
    syntax = for_unit(unit)["syntax"]
    for i, row in enumerate(syntax):
        choices = list(dict.fromkeys(item["meaning"] for item in syntax))
        if len(choices) >= 2:
            add("syntax-" + str(i+1), "beginner", "choice", "What does this code do?",
                row["meaning"], row["meaning"], code=row["code"], choices=choices,
                hint="Check the syntax section of the lesson.")
    return result


def option_id(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def decode_choice(question, value):
    return next((choice for choice in question.get("choices",[]) if option_id(choice)==value), None)


def public_question(question):
    public = {k:v for k,v in question.items() if k not in {"answer", "explanation", "code_after", "choices", "labels"}}
    if question["kind"] == "choice":
        labels = question.get("labels", {})
        choices = list(question["choices"])
        random.SystemRandom().shuffle(choices)
        public["options"] = [{"value": option_id(value), "label": labels.get(value,value)} for value in choices]
    return public


def check(question, answer):
    if question["kind"] == "order":
        answer = ",".join(part.strip() for part in answer.split(","))
    return answer.strip() == question["answer"]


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
    streak = min(int(old.get("streak",0))+1, len(INTERVALS)) if correct else 0
    next_due = now + (timedelta(days=INTERVALS[streak-1]) if correct else timedelta(minutes=10))
    record.responses[question["id"]] = {
        "correct": correct, "streak": streak, "attempts": int(old.get("attempts",0))+1,
        "due": next_due.isoformat(), "answer": answer, "reviewed": now.isoformat(),
    }
    record.last_question = ""
    return correct
